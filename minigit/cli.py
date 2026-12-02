"""CLI REPL: `mini-git>` 프롬프트에서 명령을 읽어 실행하고 결과를 출력한다.

공통 규칙
    - 명령어는 대소문자를 구분하지 않는다(INIT / init 동일).
    - 공백을 포함한 문자열 인자는 따옴표로 감싼다. 파싱은 `shlex`를 쓴다.
      닫히지 않은 따옴표처럼 해석할 수 없는 입력은 `Invalid args`로 처리한다.
    - 오류 메시지는 아래 표준 문구로 통일한다.

표준 오류 메시지
    Invalid args
    Unknown branch: <name>
    Unknown commit: <hash>
    Unknown command: <command>
    Not initialized. Run INIT <user_name>
    Branch already exists: <name>
    Cannot merge a branch into itself: <name>
    No commits yet
    No such file: <path>
    Cycle detected: commit graph is not a DAG
"""

from __future__ import annotations

import shlex
import sys
from typing import List, Optional

from . import benchmark
from .diff import diff_files
from .graph import CycleError
from .repository import MiniGitError, Repository

PROMPT = "mini-git> "

HELP_TEXT = """Commands
  INIT <user_name>              저장소 초기화 (main 브랜치, 현재 사용자 설정)
  BRANCH <branch_name>          현재 HEAD를 가리키는 브랜치 생성
  SWITCH <branch_name>          HEAD를 해당 브랜치로 이동
  COMMIT <message>              현재 HEAD를 부모로 커밋 생성
  MERGE <branch_name>           두 부모를 가진 병합 커밋 생성
  LOG [--sort-by=date|author]   커밋 목록(기본: 부모가 먼저 나오는 위상 순서)
  PATH <commit1> <commit2>      두 커밋의 무방향 최단 경로
  ANCESTORS <commit_hash>       도달 가능한 모든 조상 커밋
  SEARCH <keyword>              메시지 키워드 검색(역색인)
  SEARCH --author=<name>        작성자 검색(역색인)
  DIFF <file1> <file2>          두 텍스트 파일 줄 단위 비교
  BENCHMARK                     정렬 알고리즘 성능 실측
  STATUS                        저장소 상태 요약
  SETUSER <user_name>           작성자만 변경(다중 작성자 시연용)
  HELP                          이 도움말
  EXIT | QUIT                   종료"""


def split_command(line: str) -> List[str]:
    """한 줄을 토큰 목록으로 나눈다(따옴표 해석, 실패 시 Invalid args)."""
    try:
        return shlex.split(line, posix=True)
    except ValueError:
        raise MiniGitError("Invalid args")


def _option_value(token: str, prefix: str) -> Optional[str]:
    """`--option=value` 형식 토큰에서 값을 꺼낸다(대소문자 무시)."""
    if token.upper().startswith(prefix.upper()):
        return token[len(prefix):]
    return None


def _format_commit(commit, repo: Repository) -> str:
    """LOG 한 건의 출력 블록(헤더 + 메시지 + 부모)을 만든다."""
    branches = repo.branches_at(commit.hash)
    marker = f" [{', '.join(branches)}]" if branches else ""
    lines = [f"commit {commit.hash} ({commit.author}, {commit.date_str()}){marker}"]
    lines.append(f"    {commit.message}")
    if commit.parents:
        lines.append(f"    parents: {', '.join(commit.parents)}")
    return "\n".join(lines)


def _format_commit_list(commits) -> str:
    """검색·조상 결과의 간단 목록을 만든다."""
    lines = []
    for commit in commits:
        lines.append(f"- {commit.hash}: {commit.message}")
    return "\n".join(lines)


def execute(repo: Repository, tokens: List[str]) -> str:
    """토큰 하나를 실행하고 출력 문자열을 돌려준다(오류는 MiniGitError)."""
    if not tokens:
        return ""
    command = tokens[0].upper()
    args = tokens[1:]

    if command == "INIT":
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        repo.init(args[0])
        return (
            "Initialized repository.\n"
            f"Current branch: {repo.current_branch}\n"
            f"Current user: {repo.user}"
        )

    if command in ("SETUSER", "AUTHOR"):
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        repo.set_user(args[0])
        return f"Current user: {repo.user}"

    if command == "BRANCH":
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        repo.create_branch(args[0])
        return f"Created branch: {args[0]}"

    if command == "SWITCH":
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        repo.switch(args[0])
        return f"Switched to branch: {args[0]}"

    if command == "COMMIT":
        if not args:
            raise MiniGitError("Invalid args")
        # 따옴표를 쓰지 않고 여러 토큰을 준 경우에도 하나의 메시지로 본다.
        commit = repo.commit(" ".join(args))
        return f"[{repo.current_branch} {commit.hash}] {commit.message}"

    if command == "MERGE":
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        commit = repo.merge(args[0])
        return (
            f"[{repo.current_branch} {commit.hash}] {commit.message}\n"
            f"Parents: {commit.parents[0]}, {commit.parents[1]}"
        )

    if command == "LOG":
        sort_key = None
        if args:
            if len(args) != 1:
                raise MiniGitError("Invalid args")
            value = _option_value(args[0], "--sort-by=")
            if value is None:
                raise MiniGitError("Invalid args")
            sort_key = value.strip().lower()
            if sort_key not in ("date", "author"):
                raise MiniGitError("Invalid args")
        repo.require_initialized()
        commits = repo.sorted_log(sort_key) if sort_key else repo.log()
        if not commits:
            return "No commits yet"
        blocks = [_format_commit(commit, repo) for commit in commits]
        return "\n".join(blocks)

    if command == "PATH":
        if len(args) != 2:
            raise MiniGitError("Invalid args")
        repo.require_initialized()
        path = repo.path(args[0], args[1])
        if path is None:
            return "No path"
        return "Path: " + "->".join(path)

    if command == "ANCESTORS":
        if len(args) != 1:
            raise MiniGitError("Invalid args")
        repo.require_initialized()
        commit_hash = repo.resolve(args[0])
        found = repo.ancestors(commit_hash)
        if not found:
            return f"Ancestors of {commit_hash}: 0 commit(s)"
        return (
            f"Ancestors of {commit_hash}: {len(found)} commit(s)\n" + _format_commit_list(found)
        )

    if command == "SEARCH":
        if not args:
            raise MiniGitError("Invalid args")
        repo.require_initialized()
        author_name = _option_value(args[0], "--author=")
        if author_name is not None:
            if len(args) != 1 or not author_name.strip():
                raise MiniGitError("Invalid args")
            found = repo.search_author(author_name)
            header = f"Found {len(found)} commit(s) authored by {author_name.strip()}:"
        else:
            keyword = " ".join(args)
            found = repo.search_keyword(keyword)
            header = f'Found {len(found)} commit(s) for "{keyword}":'
        if not found:
            return header
        return header + "\n" + _format_commit_list(found)

    if command == "DIFF":
        if len(args) != 2:
            raise MiniGitError("Invalid args")
        try:
            return diff_files(args[0], args[1])
        except OSError as error:
            # OS가 알려 준 실패 경로를 그대로 사용한다(어느 파일이 문제인지 정확히 표시).
            missing = error.filename if error.filename else args[0]
            raise MiniGitError(f"No such file: {missing}")

    if command == "BENCHMARK":
        if args:
            raise MiniGitError("Invalid args")
        rows = benchmark.run_benchmark()
        return benchmark.render_table(rows, "date")

    if command == "STATUS":
        repo.require_initialized()
        return repo.status_text()

    if command == "HELP":
        return HELP_TEXT

    raise MiniGitError(f"Unknown command: {tokens[0]}")


def run_repl(repo: Optional[Repository] = None, prompt: str = PROMPT) -> int:
    """표준입력에서 명령을 읽어 실행하는 REPL 루프. 종료 코드를 돌려준다."""
    repository = repo if repo is not None else Repository()
    while True:
        try:
            sys.stdout.write(prompt)
            sys.stdout.flush()
            line = sys.stdin.readline()
        except KeyboardInterrupt:
            sys.stdout.write("\n")
            return 0
        if line == "":
            # EOF: 마지막 줄에 개행이 없으면 프롬프트만 남으므로 정리한다.
            sys.stdout.write("\n")
            return 0
        stripped = line.strip()
        if not stripped:
            continue
        try:
            tokens = split_command(stripped)
        except MiniGitError as error:
            print(error)
            continue
        if not tokens:
            continue
        if tokens[0].upper() in ("EXIT", "QUIT"):
            return 0
        try:
            output = execute(repository, tokens)
        except MiniGitError as error:
            print(error)
            continue
        except CycleError:
            print("Cycle detected: commit graph is not a DAG")
            continue
        except (BrokenPipeError, KeyboardInterrupt):
            return 0
        if output:
            print(output)
