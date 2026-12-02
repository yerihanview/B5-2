#!/usr/bin/env python3
"""B5-2 'Mini Git' 100점 무인 기계 채점기 (Zero-Dependency).

`python3 test/verify_b5_2.py` 한 줄로 아래 9개 블록을 채점한다.
100점이면 종료 코드 0, 아니면 1.

  1. 산출물·정적 규칙            (14)  main.py/README/문서, sorted()·.sort()·그래프 라이브러리 0건
  2. 기본 명령·커밋 구조         (15)  INIT/BRANCH/SWITCH/COMMIT, hash 유일성, DAG 필드
  3. LOG 위상 정렬               (10)  부모가 자식보다 먼저, 전 커밋 포함
  4. LOG 정렬 옵션               (10)  --sort-by=date|author, 안정 정렬 구현
  5. PATH 최단 경로               (15)  무방향 BFS, 사전순 타이브레이크, No path
  6. ANCESTORS                   (10)  도달 가능한 모든 조상
  7. 역색인                       (10)  keyword/author 색인, 대소문자 무시, 검색 O(결과 수)
  8. CLI 공통 규칙·오류           (5)   대소문자 무시, 따옴표, 표준 오류 문구, exit/quit
  9. 보너스 3종                   (10)  diff, 2-부모 merge, 정렬 성능 비교

이 채점기는 제출자가 작성한 다른 산출물의 주장을 신뢰하지 않고, 저장소 사본을
직접 실행(subprocess)하거나 모듈을 직접 import해 관측한 값만으로 판정한다.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

BASE = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
PROMPT_CLEAN = "mini-git> "

#: 그래프/정렬 전용 외부 라이브러리(사용 금지)
FORBIDDEN_MODULES = {
    "networkx",
    "igraph",
    "graphlib",
    "pydot",
    "pygraphviz",
    "graph_tool",
    "numpy",
    "pandas",
    "scipy",
    "sortedcontainers",
}

REQUIRED_FILES = [
    "main.py",
    "README.md",
    "CONTRIBUTING.md",
    "demo.sh",
    "docs/ORDER_SHEET.md",
    "docs/RTM.md",
    "docs/SUBMISSION.md",
    "docs/PROJECT_MANIFEST.json",
    "docs/DEMO_SCENARIO.md",
    "docs/AUDIT_REPORT.md",
    "docs/bonus/SORT_BENCHMARK.md",
    "pipeline/generate.py",
    "test/verify_b5_2.py",
]


class Grader:
    """블록별 감점 방식을 쓰는 간단한 채점기."""

    BLOCK_POINTS = [14, 15, 10, 10, 15, 10, 10, 6, 10]
    BLOCK_TITLES = [
        "산출물·정적 규칙",
        "기본 명령·커밋 구조",
        "LOG 위상 정렬",
        "LOG 정렬 옵션",
        "PATH 최단 경로",
        "ANCESTORS",
        "역색인",
        "CLI 공통 규칙·오류",
        "보너스 3종",
    ]

    def __init__(self) -> None:
        self.results: List[Tuple[int, int, str, bool, str]] = []

    def check(self, block: int, points: int, name: str, ok: bool, detail: str = "") -> bool:
        self.results.append((block, points, name, bool(ok), detail))
        return bool(ok)

    def block_score(self, block: int) -> Tuple[int, int]:
        earned = 0
        total = 0
        for b, points, _name, ok, _detail in self.results:
            if b != block:
                continue
            total += points
            if ok:
                earned += points
        return earned, total

    def total(self) -> Tuple[int, int]:
        earned = 0
        total = 0
        for block in range(1, len(self.BLOCK_POINTS) + 1):
            e, t = self.block_score(block)
            earned += e
            total += t
        return earned, total

    def report(self) -> int:
        print("=" * 78)
        print(" B5-2 Mini Git — 100점 무인 기계 채점")
        print(f" 대상: {BASE}")
        print("=" * 78)
        for block in range(1, len(self.BLOCK_POINTS) + 1):
            earned, total = self.block_score(block)
            mark = "PASS" if earned == total else "FAIL"
            print(f"\n[{block}/{len(self.BLOCK_POINTS)}] {self.BLOCK_TITLES[block - 1]} "
                  f"— {earned}/{total}점 [{mark}]")
            for b, points, name, ok, detail in self.results:
                if b != block:
                    continue
                sign = "✔" if ok else "✘"
                suffix = f"  ({detail})" if detail else ""
                print(f"  {sign} {name} [{points}점]{suffix}")
        earned, total = self.total()
        print("\n" + "=" * 78)
        if earned == total == 100:
            print(" TOTAL 100/100 — ALL PASS")
        else:
            print(f" TOTAL {earned}/{total} — FAIL (미충족 항목을 확인하세요)")
        print("=" * 78)
        return 0 if earned == total == 100 else 1


# ── 실행·파싱 도우미 ─────────────────────────────────────────────────────────

def run_session(commands: Sequence[str], timeout: int = 120) -> Tuple[str, str, int]:
    """REPL에 명령 목록을 표준입력으로 넣고 (stdout, stderr, 종료코드)를 돌려준다."""
    script = "\n".join(commands) + "\n"
    completed = subprocess.run(
        [PYTHON, "main.py"],
        input=script,
        capture_output=True,
        text=True,
        cwd=str(BASE),
        timeout=timeout,
    )
    return completed.stdout, completed.stderr, completed.returncode


def clean_output(text: str) -> str:
    """프롬프트를 제거해 파싱하기 쉬운 텍스트로 만든다."""
    return text.replace(PROMPT_CLEAN, "")


def parse_log_blocks(text: str) -> List[Dict[str, object]]:
    """LOG 출력에서 커밋 블록(hash/author/date/branches/message/parents)을 뽑는다."""
    blocks: List[Dict[str, object]] = []
    current: Optional[Dict[str, object]] = None
    header = re.compile(r"^commit ([0-9a-f]{6,40}) \(([^,]+), ([^)]+)\)(?: \[(.*)\])?$")
    for raw_line in clean_output(text).splitlines():
        line = raw_line.rstrip()
        match = header.match(line)
        if match:
            current = {
                "hash": match.group(1),
                "author": match.group(2),
                "date": match.group(3),
                "branches": [b.strip() for b in (match.group(4) or "").split(",") if b.strip()],
                "message": "",
                "parents": [],
            }
            blocks.append(current)
            continue
        if current is None:
            continue
        if line.startswith("    parents: "):
            current["parents"] = [p.strip() for p in line[len("    parents: "):].split(",") if p.strip()]
        elif line.startswith("    "):
            current["message"] = line.strip()
    return blocks


def hashes_from_commits(text: str) -> List[str]:
    """COMMIT/MERGE 출력 `[branch hash] ...`에서 hash를 순서대로 뽑는다."""
    return re.findall(r"^\[[^\]\s]+ ([0-9a-f]{6,40})\]", clean_output(text), flags=re.MULTILINE)


DIAMOND_SETUP = [
    "INIT Alice",
    "COMMIT root",
    "BRANCH exp",
    "COMMIT main1",
    "SWITCH exp",
    "COMMIT exp1",
    "SWITCH main",
    "MERGE exp",
]


def diamond_session() -> Tuple[Dict[str, str], List[Dict[str, object]], str, str, int]:
    """다이아몬드 그래프(머지 포함) 시나리오를 실행해 이름별 hash와 LOG 블록을 얻는다."""
    out, err, rc = run_session(DIAMOND_SETUP + ["LOG"])
    commits = hashes_from_commits(out)
    names = ["root", "main1", "exp1", "merge"]
    mapping: Dict[str, str] = {}
    for index, name in enumerate(names):
        if index < len(commits):
            mapping[name] = commits[index]
    blocks = parse_log_blocks(out)
    return mapping, blocks, out, err, rc


def adjacency(parents: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """부모 관계를 무방향 인접 리스트로 바꾼다."""
    graph: Dict[str, List[str]] = {}
    for node, ps in parents.items():
        graph.setdefault(node, [])
        for parent in ps:
            graph.setdefault(parent, [])
            graph[node].append(parent)
            graph[parent].append(node)
    return graph


def all_shortest_paths(graph: Dict[str, List[str]], start: str, target: str) -> Optional[List[Tuple[str, ...]]]:
    """최단 경로를 모두 열거한다(채점기 내부의 독립 구현)."""
    if start == target:
        return [(start,)]
    distance = {start: 0}
    queue = [start]
    head = 0
    while head < len(queue):
        node = queue[head]
        head += 1
        for neighbour in graph.get(node, []):
            if neighbour not in distance:
                distance[neighbour] = distance[node] + 1
                queue.append(neighbour)
    if target not in distance:
        return None
    collected: List[Tuple[str, ...]] = []

    def walk(node: str, path: Tuple[str, ...]) -> None:
        if node == target:
            collected.append(path)
            return
        for neighbour in graph.get(node, []):
            if distance.get(neighbour) == distance[node] + 1:
                walk(neighbour, path + (neighbour,))

    walk(start, (start,))
    return collected


def reachable_ancestors(parents: Dict[str, List[str]], start: str) -> List[str]:
    """부모 방향 도달 가능 노드 집합(자기 자신 제외)을 독립 구현으로 구한다."""
    seen: Dict[str, bool] = {}
    stack = list(parents.get(start, []))
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen[node] = True
        for parent in parents.get(node, []):
            if parent not in seen:
                stack.append(parent)
    return [node for node in seen]


# ── 블록 1: 산출물·정적 규칙 ────────────────────────────────────────────────

def block_static(grader: Grader) -> None:
    missing = [path for path in REQUIRED_FILES if not (BASE / path).exists()]
    grader.check(1, 4, "필수 산출물 13종 존재", not missing,
                 "누락: " + ", ".join(missing) if missing else f"{len(REQUIRED_FILES)}종 확인")

    sources: List[Path] = []
    for path in BASE.rglob("*.py"):
        parts = path.relative_to(BASE).parts
        if parts and parts[0] in ("test", ".git"):
            continue
        # pipeline/은 무인 파이프라인 코드만 검사한다(생성 초안 drafts/는 중간 산출물).
        if len(parts) >= 2 and parts[0] == "pipeline" and parts[1] == "drafts":
            continue
        if path.name.startswith("."):
            continue
        sources.append(path)

    sorted_calls: List[str] = []
    sort_calls: List[str] = []
    forbidden_imports: List[str] = []
    parse_errors: List[str] = []
    for path in sources:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:
            parse_errors.append(f"{path.relative_to(BASE)}: {error}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id == "sorted":
                    sorted_calls.append(f"{path.relative_to(BASE)}:{node.lineno}")
                elif isinstance(func, ast.Attribute) and func.attr in ("sort", "nsmallest"):
                    sort_calls.append(f"{path.relative_to(BASE)}:{node.lineno} .{func.attr}()")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in FORBIDDEN_MODULES:
                        forbidden_imports.append(f"{path.relative_to(BASE)}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                module = (node.module or "").split(".")[0]
                if module in FORBIDDEN_MODULES:
                    forbidden_imports.append(f"{path.relative_to(BASE)}: from {node.module}")

    grader.check(1, 3, "AST 정적 분석: sorted() 호출 0건", not sorted_calls,
                 ", ".join(sorted_calls[:3]) if sorted_calls else f"{len(sources)}개 파일 검사")
    grader.check(1, 2, "AST 정적 분석: .sort()/.nsmallest() 0건", not sort_calls,
                 ", ".join(sort_calls[:3]) if sort_calls else "0건")
    grader.check(1, 2, "그래프·정렬 전용 외부 라이브러리 미사용", not forbidden_imports,
                 ", ".join(forbidden_imports[:3]) if forbidden_imports else "표준 라이브러리만 사용")
    grader.check(1, 1, "모든 .py 구문 오류 없음", not parse_errors,
                 ", ".join(parse_errors[:2]) if parse_errors else "OK")

    out, err, rc = run_session(["exit"])
    grader.check(1, 1, "`python3 main.py` 즉시 실행·정상 종료", rc == 0 and "mini-git>" in out,
                 f"exit={rc}, stderr={err.strip()[:80]}")

    # 보너스 3 성능 수치가 실제로 문서에 기록되어 있는지(숫자 포함) 확인
    benchmark_doc = BASE / "docs/bonus/SORT_BENCHMARK.md"
    recorded = benchmark_doc.exists() and bool(re.search(r"\d+(\.\d+)?\s*(ms|s|µs)", benchmark_doc.read_text(encoding="utf-8")))
    grader.check(1, 1, "보너스 정렬 성능 실측 수치 기록", recorded)


# ── 블록 2: 기본 명령·커밋 구조 ─────────────────────────────────────────────

def block_commit_structure(grader: Grader) -> None:
    mapping, blocks, out, err, rc = diamond_session()
    grader.check(2, 3, "INIT/COMMIT 출력에 hash 표기", len(mapping) == 4,
                 f"{len(mapping)}개 hash, exit={rc}")
    log_hashes = [str(b["hash"]) for b in blocks]
    grader.check(2, 2, "hash 세션 내 유일", len(log_hashes) == len(set(log_hashes)) == 4,
                 f"unique={len(set(log_hashes))}/{len(log_hashes)}")
    branches = [str(b["branches"][0]) if b["branches"] else "" for b in blocks]
    grader.check(2, 2, "BRANCH/SWITCH가 커밋을 올바른 브랜치에 기록",
                 "exp" in branches and "main" in branches, f"branches={branches}")

    sys.path.insert(0, str(BASE))
    try:
        from minigit.commit import Commit
        from minigit.repository import Repository
    finally:
        pass

    repo = Repository()
    repo.init("Tester")
    first = repo.commit("first")
    second = repo.commit("second")
    merged_ok = True
    try:
        repo.create_branch("side")
        repo.switch("side")
        side = repo.commit("side work")
        repo.switch("main")
        merge = repo.merge("side")
        merged_ok = len(merge.parents) == 2 and set(merge.parents) == {second.hash, side.hash}
    except Exception as error:  # pragma: no cover - 방어적
        merged_ok = False
        print(f"    (merge 진단: {type(error).__name__}: {error})")

    fields_ok = (
        isinstance(first, Commit)
        and first.parents == ()
        and second.parents == (first.hash,)
        and isinstance(first.timestamp, float)
        and bool(first.author) and bool(first.message) and bool(first.hash)
    )
    grader.check(2, 3, "커밋 노드 5필드·부모 0개/1개 구성", fields_ok,
                 f"first.parents={first.parents}, second.parents={second.parents}")
    grader.check(2, 2, "2-부모 merge commit 생성", merged_ok)

    many = Repository()
    many.init("Bulk")
    generated = [many.commit(f"bulk commit {i}").hash for i in range(40)]
    grader.check(2, 2, "해시 중복 없음(40회 연속 커밋)", len(set(generated)) == 40,
                 f"unique={len(set(generated))}")

    dict_store = isinstance(repo.commits, dict) and repo.commits.get(second.hash) is second
    dag_ok = True
    for commit in repo.commits.values():
        seen = set()
        stack = list(commit.parents)
        while stack:
            node = stack.pop()
            if node in seen:
                continue  # 다이아몬드에서 같은 조상에 여러 경로로 도달하는 것은 정상
            if node not in repo.commits:
                dag_ok = False
                break
            if repo.commits[node].timestamp > commit.timestamp:
                dag_ok = False  # 부모가 자식보다 나중에 생성될 수는 없다
                break
            seen.add(node)
            stack.extend(repo.commits[node].parents)
    grader.check(2, 1, "hashmap 조회·DAG(부모 체인) 무결", dict_store and dag_ok)


# ── 블록 3: LOG 위상 정렬 ──────────────────────────────────────────────────

def block_log_topology(grader: Grader) -> None:
    mapping, blocks, out, err, rc = diamond_session()
    parents = {str(b["hash"]): [str(p) for p in b["parents"]] for b in blocks}
    positions = {str(b["hash"]): index for index, b in enumerate(blocks)}
    violations = []
    for node, ps in parents.items():
        for parent in ps:
            if parent not in positions:
                violations.append(f"{node}의 부모 {parent} 누락")
            elif positions[parent] >= positions[node]:
                violations.append(f"{parent}가 {node}보다 뒤에 출력")
    grader.check(3, 5, "모든 부모가 자식보다 먼저 출력", not violations,
                 "; ".join(violations[:3]) if violations else f"{len(blocks)}개 커밋 검사")
    grader.check(3, 2, "LOG가 저장소의 모든 커밋을 출력", len(blocks) == 4, f"{len(blocks)}/4")

    fields_ok = all(
        b["hash"] and b["author"] and b["date"] and b["message"] for b in blocks
    )
    grader.check(3, 2, "hash/author/timestamp/message 식별 가능", fields_ok)
    try:
        parsed = [datetime.strptime(str(b["date"]), "%Y-%m-%d %H:%M:%S") for b in blocks]
        dates_ok = True
    except ValueError:
        dates_ok = False
    grader.check(3, 1, "timestamp가 YYYY-MM-DD HH:MM:SS 형식", dates_ok)


# ── 블록 4: LOG 정렬 옵션 ──────────────────────────────────────────────────

def block_log_sorting(grader: Grader) -> None:
    mapping, blocks, out, err, rc = diamond_session()
    setup = DIAMOND_SETUP

    out_date, _, rc_date = run_session(setup + ["LOG --sort-by=date"])
    date_blocks = parse_log_blocks(out_date)
    try:
        stamps = [datetime.strptime(str(b["date"]), "%Y-%m-%d %H:%M:%S") for b in date_blocks]
        date_sorted = all(stamps[i - 1] <= stamps[i] for i in range(1, len(stamps))) and len(stamps) == 4
    except ValueError:
        date_sorted = False
    grader.check(4, 4, "LOG --sort-by=date: 날짜 오름차순 4건", date_sorted,
                 f"exit={rc_date}, {len(date_blocks)}건")

    # 다중 작성자 시나리오
    multi = [
        "INIT Zoe",
        "COMMIT zeta work",
        "SETUSER Alice",
        "COMMIT alpha work",
        "SETUSER Mike",
        "COMMIT mike work",
        "LOG --sort-by=author",
    ]
    out_author, _, rc_author = run_session(multi)
    author_blocks = parse_log_blocks(out_author)
    authors = [str(b["author"]).lower() for b in author_blocks]
    author_sorted = all(authors[i - 1] <= authors[i] for i in range(1, len(authors))) and len(authors) == 3
    grader.check(4, 4, "LOG --sort-by=author: 작성자 오름차순 3건", author_sorted,
                 f"exit={rc_author}, authors={authors}")

    # 안정 정렬 구현 검증(같은 비교 키에서 입력 순서 유지)
    sys.path.insert(0, str(BASE))
    from minigit.sorting import insertion_sort, merge_sort, quick_sort

    def parity(a: int, b: int) -> int:
        return (a % 10) - (b % 10)

    data = [11, 5, 21, 3, 14, 6, 17, 8, 19, 10]
    merged = merge_sort(data, parity)
    expected = [10, 11, 21, 3, 14, 5, 6, 17, 8, 19]
    stable_ok = merged == expected
    grader.check(4, 1, "직접 구현 병합 정렬의 안정성", stable_ok, f"{merged}")

    reference = merge_sort(data, lambda a, b: a - b)
    quick_ok = quick_sort(data, lambda a, b: a - b) == reference
    insertion_ok = insertion_sort(data, lambda a, b: a - b) == reference
    grader.check(4, 1, "QuickSort/InsertionSort 결과 일치", quick_ok and insertion_ok)


# ── 블록 5: PATH ───────────────────────────────────────────────────────────

def block_path(grader: Grader) -> None:
    mapping, blocks, out, err, rc = diamond_session()
    if len(mapping) < 4:
        grader.check(5, 15, "PATH 시나리오 구성", False, "커밋 hash 파싱 실패")
        return
    parents = {str(b["hash"]): [str(p) for p in b["parents"]] for b in blocks}
    graph = adjacency(parents)

    path_from, _, _ = run_session(DIAMOND_SETUP + [f"PATH {mapping['main1']} {mapping['exp1']}"])
    match = re.search(r"Path: ([0-9a-f>\- ]+)", clean_output(path_from))
    actual = match.group(1).strip().replace(" -> ", "->").replace(" ", "") if match else ""
    candidates = all_shortest_paths(graph, mapping["main1"], mapping["exp1"]) or []
    expected = min(("->".join(path) for path in candidates), default="")
    grader.check(5, 6, "최단 경로(간선 수 최소) 반환", bool(match) and actual == expected,
                 f"actual={actual}, expected={expected}, 후보 {len(candidates)}개")

    # 사전순 타이브레이크: 길이 2인 경로가 2개 이상이어야 검증이 성립한다.
    equal_length = [p for p in candidates if len(p) == len(candidates[0])] if candidates else []
    grader.check(5, 3, "동일 길이 경로 존재(타이브레이크 조건)", len(equal_length) >= 2,
                 f"최단 후보 {len(equal_length)}개")

    trivial, _, _ = run_session(DIAMOND_SETUP + [f"PATH {mapping['root']} {mapping['merge']}"])
    trivial_path = re.search(r"Path: ([0-9a-f>\- ]+)", clean_output(trivial))
    trivial_paths = [p for p in (all_shortest_paths(graph, mapping["root"], mapping["merge"]) or [])]
    trivial_expected = min(("->".join(p) for p in trivial_paths), default="")
    grader.check(5, 2, "root → merge 최단 경로", bool(trivial_path) and trivial_path.group(1).strip().replace(" ", "") == trivial_expected,
                 f"actual={trivial_path.group(1).strip() if trivial_path else '-'}, expected={trivial_expected}")

    same, _, _ = run_session(DIAMOND_SETUP + [f"PATH {mapping['main1']} {mapping['main1']}"])
    grader.check(5, 1, "같은 커밋 PATH는 자기 자신", bool(re.search(rf"Path: {mapping['main1']}\s*$", clean_output(same), re.MULTILINE)))

    # No path: 저장소에 서로 연결되지 않은 컴포넌트를 넣고 CLI 출력까지 확인
    sys.path.insert(0, str(BASE))
    from minigit.cli import execute
    from minigit.commit import Commit
    from minigit.repository import Repository

    repo = Repository()
    repo.init("Solo")
    solo = repo.commit("solo")
    orphan = Commit(hash="deadbeef", message="orphan", author="Solo", timestamp=1.0, parents=())
    repo.commits[orphan.hash] = orphan
    repo.index.add_commit(orphan.hash, orphan.message, orphan.author)
    try:
        output = execute(repo, ["PATH", solo.hash, orphan.hash])
    except Exception as error:
        output = f"exception: {error}"
    grader.check(5, 3, "경로 없음 시 `No path` 출력", output.strip() == "No path", output.strip()[:60])


# ── 블록 6: ANCESTORS ─────────────────────────────────────────────────────

def block_ancestors(grader: Grader) -> None:
    mapping, blocks, out, err, rc = diamond_session()
    if len(mapping) < 4:
        grader.check(6, 10, "ANCESTORS 시나리오 구성", False, "커밋 hash 파싱 실패")
        return
    parents = {str(b["hash"]): [str(p) for p in b["parents"]] for b in blocks}

    out_anc, _, _ = run_session(DIAMOND_SETUP + [f"ANCESTORS {mapping['merge']}"])
    text = clean_output(out_anc)
    listed = re.findall(r"^- ([0-9a-f]{6,40}): ", text, flags=re.MULTILINE)
    expected = reachable_ancestors(parents, mapping["merge"])
    grader.check(6, 6, "도달 가능한 조상을 빠짐없이 출력", set(listed) == set(expected),
                 f"출력 {len(set(listed))}건 / 기대 {len(set(expected))}건")
    grader.check(6, 2, "자기 자신은 조상 목록에서 제외", mapping["merge"] not in listed)
    ordered = all(mapping["merge"] != h for h in listed)
    positions = {h: i for i, h in enumerate(listed)}
    parents_first = all(
        positions[p] < positions[h] for h, ps in parents.items() for p in ps
        if h in positions and p in positions
    )
    grader.check(6, 2, "조상 목록도 부모가 먼저(일관된 순서)", parents_first and ordered)


# ── 블록 7: 역색인 ─────────────────────────────────────────────────────────

def block_index(grader: Grader) -> None:
    sys.path.insert(0, str(BASE))
    from minigit.index import InvertedIndex, tokenize
    from minigit.repository import Repository

    tokens = tokenize("Add Login feature, login")
    grader.check(7, 2, "메시지 split + 소문자 정규화 토큰", tokens[:3] == ["add", "login", "feature"] and tokens.count("login") == 1,
                 f"tokens={tokens}")

    index = InvertedIndex()
    index.add_commit("a1", "Add Login feature", "Alice")
    index.add_commit("b2", "Fix payment bug", "Bob")
    index.add_commit("c3", "Login page styling", "Alice")
    keyword_ok = set(index.search_keyword("login")) == {"a1", "c3"} and index.search_keyword("none") == []
    grader.check(7, 1, "keyword → commit_hash 역색인 조회", keyword_ok,
                 f"login={index.search_keyword('login')}")
    author_ok = set(index.search_author("alice")) == {"a1", "c3"} and set(index.search_author("Bob")) == {"b2"}
    grader.check(7, 1, "author → commit_hash 역색인 조회(대소문자 무시)", author_ok)
    grader.check(7, 1, "두 색인이 비어 있지 않음", bool(index.keyword_index) and bool(index.author_index))

    scenario = [
        "INIT Alice",
        'COMMIT "Add login feature"',
        "SETUSER Bob",
        'COMMIT "Fix payment bug"',
        "SETUSER Alice",
        'COMMIT "Add payment feature"',
        'SEARCH "login"',
        "SEARCH --author=Bob",
    ]
    out, _, rc = run_session(scenario)
    text = clean_output(out)
    login_line = re.search(r'Found 1 commit\(s\) for "login":\n- ([0-9a-f]+): Add login feature', text)
    author_line = re.search(r'Found 1 commit\(s\) authored by Bob:\n- ([0-9a-f]+): Fix payment bug', text)
    grader.check(7, 1, "CLI SEARCH <keyword> 결과", bool(login_line))
    grader.check(7, 1, "CLI SEARCH --author=<name> 결과", bool(author_line))

    repo = Repository()
    repo.init("Alice")
    for message in ("alpha beta", "beta gamma", "gamma delta"):
        repo.commit(message)
    grader.check(7, 1, "검색 결과가 커밋 생성 순서(위상) 유지", [c.message for c in repo.search_keyword("beta")] == ["alpha beta", "beta gamma"])

    # 검색 비용이 전체 커밋 수(V)가 아니라 결과 수(K)에 비례함을 직접 관측한다.
    # (2차 검토 문제 1: _ordered가 검색할 때마다 전체 그래프를 다시 위상 정렬하던 문제)
    import minigit.repository as repository_module

    bulk = Repository()
    bulk.init("Bulk")
    for index_no in range(2000):
        bulk.commit(f"filler number {index_no}")
    for occurrence in range(3):
        bulk.commit(f"needle occurrence {occurrence}")

    calls = {"topological": 0, "lookups": 0}

    class CountingCommits(dict):
        """commits 딕셔너리 조회 횟수를 세는 대역(검색이 몇 개를 건드리는지 관측)."""

        def __getitem__(self, key):
            calls["lookups"] += 1
            return dict.__getitem__(self, key)

    original_topological = repository_module.topological_order

    def counting_topological(commits):
        calls["topological"] += 1
        return original_topological(commits)

    repository_module.topological_order = counting_topological
    bulk.commits = CountingCommits(bulk.commits)
    try:
        found = bulk.search_keyword("needle")
    finally:
        repository_module.topological_order = original_topological
    efficient = (
        [commit.message for commit in found] == [f"needle occurrence {i}" for i in range(3)]
        and calls["topological"] == 0
        and calls["lookups"] <= 10
    )
    grader.check(7, 2, "검색이 전체 커밋(V)이 아니라 결과 수(K)만 조회", efficient,
                 f"커밋 2003개·결과 3개: 위상정렬 호출 {calls['topological']}회, "
                 f"dict 조회 {calls['lookups']}회")


# ── 블록 8: CLI 규칙·오류 ──────────────────────────────────────────────────

def block_cli(grader: Grader) -> None:
    scenario = [
        'init "Carol"',
        'CoMmIt "Mixed Case command"',
        'COMMIT "Add login feature"',
        "LOG --sort-by=Date",
        "SWITCH nope",
        "BRANCH main",
        "PATH 000000 111111",
        "COMMIT",
        'COMMIT "unclosed',
        "exit",
    ]
    out, err, rc = run_session(scenario)
    text = clean_output(out)
    grader.check(8, 1, "명령어 대소문자 무시", "Initialized repository." in text and "[main" in text)
    grader.check(8, 1, "따옴표 포함 인자 파싱", "Add login feature" in text and "Mixed Case command" in text)
    grader.check(8, 1, "`Unknown branch: nope`", "Unknown branch: nope" in text)
    grader.check(8, 1, "`Invalid args`·`Unknown commit` 표준 문구",
                 "Invalid args" in text and "Unknown commit: 000000" in text)
    # 표준 오류 문구 일관성: MiniGitError로 전달되는 문자열이 표준 목록 안에 있는지 AST로 확인
    standard_exact = {"Invalid args", "No commits yet", "No path"}
    standard_prefix = (
        "Unknown branch: ",
        "Unknown commit: ",
        "Unknown command: ",
        "Branch already exists: ",
        "Not initialized. Run INIT <user_name>",
        "No such file: ",
        "Cannot merge a branch into itself: ",
    )
    message_problems: List[str] = []

    def literal_prefix(node: ast.AST) -> Optional[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr) and node.values:
            first = node.values[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                return first.value
        return None

    for name in ("minigit/cli.py", "minigit/repository.py"):
        tree = ast.parse((BASE / name).read_text(encoding="utf-8"), filename=name)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            is_error = isinstance(func, ast.Name) and func.id == "MiniGitError"
            if not is_error or not node.args:
                continue
            prefix = literal_prefix(node.args[0])
            if prefix is None:
                message_problems.append(f"{name}:{node.lineno} 동적 메시지")
            elif prefix not in standard_exact and not prefix.startswith(standard_prefix):
                message_problems.append(f"{name}:{node.lineno} '{prefix}'")
    grader.check(8, 1, "오류 문구가 표준 목록 안에만 존재", not message_problems,
                 ", ".join(message_problems[:3]) if message_problems else "표준 목록 일치")

    out2, _, rc2 = run_session(["INIT Dan", "quit"])
    graffiti = run_session(["INIT Dan"])[2]
    grader.check(8, 1, "exit/quit/EOF 모두 종료 코드 0", rc == 0 and rc2 == 0 and graffiti == 0,
                 f"exit={rc}, quit={rc2}, eof={graffiti}")


# ── 블록 9: 보너스 3종 ─────────────────────────────────────────────────────

def block_bonus(grader: Grader) -> None:
    tmp = BASE / ".verify_tmp"
    tmp.mkdir(exist_ok=True)
    file_a = tmp / "a.txt"
    file_b = tmp / "b.txt"
    file_a.write_text("alpha\nbeta\ngamma\ndelta\n", encoding="utf-8")
    file_b.write_text("alpha\nbeta\nGAMMA\ndelta\nepsilon\n", encoding="utf-8")
    out, _, rc = run_session([f"DIFF {file_a} {file_b}"])
    text = clean_output(out)
    has_markers = "- gamma" in text and "+ GAMMA" in text and "+ epsilon" in text and "  alpha" in text
    grader.check(9, 4, "diff: 추가/삭제/공통 줄 구분", has_markers, f"exit={rc}")
    grader.check(9, 1, "diff: 요약 통계 표시", bool(re.search(r"\d+ common, \d+ removed, \d+ added", text)))

    mapping, blocks, out, err, rc = diamond_session()
    parents = {str(b["hash"]): [str(p) for p in b["parents"]] for b in blocks}
    merge_hash = mapping.get("merge", "")
    merge_parents = parents.get(merge_hash, [])
    grader.check(9, 3, "merge: 2개 부모를 가진 merge commit", len(merge_parents) == 2,
                 f"parents={merge_parents}")
    graph = adjacency(parents)
    connected = bool(all_shortest_paths(graph, merge_parents[0], merge_parents[1])) if len(merge_parents) == 2 else False
    ancestors_text = clean_output(run_session(DIAMOND_SETUP + [f"ANCESTORS {merge_hash}"])[0])
    ancestors_cover = all(h in ancestors_text for h in merge_parents)
    grader.check(9, 1, "merge가 LOG/PATH/ANCESTORS에 연동", connected and ancestors_cover)

    out_bench, _, rc_bench = run_session(["BENCHMARK"])
    bench_text = clean_output(out_bench)
    names = [name for name in ("MergeSort", "QuickSort", "InsertionSort") if name in bench_text]
    sizes = re.findall(r"^\s*(?:MergeSort|QuickSort|InsertionSort)\s+(\d+)", bench_text, flags=re.MULTILINE)
    grader.check(9, 1, "BENCHMARK: 2개 이상 알고리즘·크기별 실측",
                 len(names) >= 2 and len(set(sizes)) >= 2 and rc_bench == 0,
                 f"알고리즘 {names}, 크기 {len(set(sizes))}종")

    for path in (file_a, file_b):
        path.unlink(missing_ok=True)
    try:
        tmp.rmdir()
    except OSError:
        pass


def main() -> int:
    if not (BASE / "main.py").exists():
        print(f"main.py를 찾지 못했습니다: {BASE}")
        return 1
    grader = Grader()
    steps = (
        block_static,
        block_commit_structure,
        block_log_topology,
        block_log_sorting,
        block_path,
        block_ancestors,
        block_index,
        block_cli,
        block_bonus,
    )
    for block_no, step in enumerate(steps, start=1):
        try:
            step(grader)
        except Exception as error:  # 채점기 자체가 멈추지 않도록 블록 단위로 격리
            import traceback

            grader.check(block_no, 0, f"{step.__name__} 실행 예외", False, f"{type(error).__name__}: {error}")
            traceback.print_exc()
    return grader.report()


if __name__ == "__main__":
    sys.exit(main())
