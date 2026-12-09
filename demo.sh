#!/usr/bin/env bash
# ==============================================================================
# B5-2 CLI Mini Git — 연속 저장소 대화형 시연 러너
#
#   Step 1  DAG 생성 — INIT / COMMIT / BRANCH / SWITCH / MERGE
#   Step 2  정렬 — 부모가 먼저 나오는 위상 정렬 + --sort-by=date
#   Step 3  기존 DAG 확장 — SETUSER + LOG --sort-by=author
#   Step 4  그래프 탐색 — PATH(무방향 최단 경로·사전순 타이브레이크), ANCESTORS
#   Step 5  역색인 검색 — SEARCH
#   이후 보너스 시연 및 자체 채점
#
# 사용법:
#   bash demo.sh                     # 엔터(Enter)를 누르며 명령 하나씩 진행
#   bash demo.sh --non-interactive   # 무인 스모크 테스트 (CI/자동 검증용)
# ==============================================================================
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m'

INTERACTIVE=1
for arg in "$@"; do
    case "$arg" in
        --non-interactive|-y|--yes) INTERACTIVE=0 ;;
        -h|--help)
            echo "사용법: bash demo.sh [--non-interactive]"
            exit 0 ;;
    esac
done

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# README의 최소 지원 버전(Python 3.10)을 실제로 확인한다.
PYTHON=""
for candidate in "${MINIGIT_PYTHON:-}" "$SCRIPT_DIR/.venv/bin/python" python3 python python3.15 python3.14 python3.13 python3.12 python3.11 python3.10; do
    [ -n "$candidate" ] || continue
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done
if [ -z "$PYTHON" ]; then
    echo "[FAIL] Python 3.10 이상이 필요합니다. 현재 PATH에서 호환 버전을 찾지 못했습니다." >&2
    echo "Python 3.10 이상을 설치하거나 활성화한 후 bash demo.sh를 다시 실행하세요." >&2
    echo "직접 지정: MINIGIT_PYTHON=/path/to/python3.12 bash demo.sh" >&2
    exit 1
fi

cd "$SCRIPT_DIR"

# 하나의 Repository를 시연 종료까지 유지한다.
"$PYTHON" - "$INTERACTIVE" <<'PY_DEMO'
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from minigit.cli import execute, split_command
from minigit.repository import Repository

# Colors apply only to terminal output; redirected logs remain plain text.
BLUE = "\033[94m" if sys.stdout.isatty() else ""
YELLOW = "\033[93m" if sys.stdout.isatty() else ""
RESET = "\033[0m" if sys.stdout.isatty() else ""

repo = Repository()
terminal = None
if sys.argv[1] == "1":
    try:
        terminal = open("/dev/tty", "r")
    except OSError:
        pass

def pause(description):
    if terminal is not None:
        print(f"\n{YELLOW}▶ [Enter] {description}{RESET}", flush=True)
    else:
        print(f"\n{YELLOW}▶ {description}{RESET}", flush=True)
    if terminal is not None:
        if not terminal.readline():
            raise SystemExit(0)

def banner(title):
    print("\n" + BLUE + "=" * 70)
    print(title)
    print("=" * 70 + RESET, flush=True)

def run(number, command, description):
    pause(f"[{number}] {description}")
    print(f"\n[{number}] mini-git> {command}", flush=True)
    result = execute(repo, split_command(command))
    if result:
        print(result, flush=True)
    return repo.head_hash()

def main():
    banner("B5-2 CLI Mini Git — 하나의 저장소로 연속 시연")
    print(f"Python: {sys.version.split()[0]}")

    banner("Step 1 /5 — DAG 생성")
    run("1-1", 'INIT "Alice"', "Alice를 현재 사용자로 설정하고 저장소 초기화")
    root = run("1-2", 'COMMIT "Initial commit"', "부모가 없는 최초 커밋 생성")
    run("1-3", "BRANCH feature", "현재 커밋을 가리키는 feature 브랜치 생성")
    dashboard = run("1-4", 'COMMIT "Add main dashboard"', "main 브랜치에 Dashboard 커밋 추가")
    run("1-5", "SWITCH feature", "현재 브랜치를 feature로 전환")
    login = run("1-6", 'COMMIT "Add login feature"', "feature 브랜치에 Login 커밋 추가")
    run("1-7", "SWITCH main", "현재 브랜치를 main으로 전환")
    merge = run("1-8", "MERGE feature", "main과 feature의 커밋을 부모로 하는 병합 커밋 생성")
    print(f"\nroot={root} dashboard={dashboard} login={login} merge={merge}")

    banner("Step 2 /5 — 정렬")
    run("2-1", "LOG", "부모가 자식보다 먼저 나오도록 커밋 목록 조회")
    run("2-2", "LOG --sort-by=date", "생성 시각 오름차순으로 커밋 목록 정렬")

    banner("Step 3 /5 — 기존 DAG 확장")
    run("3-1", 'SETUSER "Zoe"', "현재 작성자를 Zoe로 변경")
    run("3-2", 'COMMIT "Write design doc"', "Zoe의 설계 문서 커밋 추가")
    run("3-3", 'SETUSER "Bob"', "현재 작성자를 Bob으로 변경")
    run("3-4", 'COMMIT "Fix payment bug"', "Bob의 결제 버그 수정 커밋 추가")
    run("3-5", "LOG --sort-by=author", "작성자 이름 오름차순으로 전체 커밋 목록 정렬")

    banner("Step 4 /5 — 그래프 탐색")
    print(f"최단 경로 후보: {dashboard}->{merge}->{login}")
    print(f"             {dashboard}->{root}->{login}")
    run("4-1", f"PATH {dashboard} {login}", "Dashboard와 Login 커밋 사이의 무방향 최단 경로 탐색")
    run("4-2", f"PATH {root} {merge}", "최초 커밋과 병합 커밋 사이의 무방향 최단 경로 탐색")
    run("4-3", f"ANCESTORS {merge}", "병합 커밋의 모든 조상 탐색")

    banner("Step 5 /5 — 역색인 검색")
    run("5-1", 'SEARCH "login"', "login 키워드가 포함된 커밋 검색")
    run("5-2", "SEARCH --author=Bob", "작성자가 Bob인 커밋 검색")
    run("5-3", 'SEARCH "payment bug"', "payment와 bug가 모두 포함된 커밋 검색")

    banner("보너스 시연")
    with tempfile.TemporaryDirectory(prefix="b5_2_demo_") as work:
        before = Path(work) / "before.txt"
        after = Path(work) / "after.txt"
        before.write_text("alpha\nbeta\ngamma\ndelta\n", encoding="utf-8")
        after.write_text("alpha\nbeta\nGAMMA\ndelta\nepsilon\n", encoding="utf-8")
        run("B-1", f"DIFF {json.dumps(str(before))} {json.dumps(str(after))}", "두 텍스트 파일의 줄 단위 차이 비교")
        run("B-2", "BENCHMARK", "정렬 알고리즘별 실행 시간 비교")

    banner("자체 검증 — 별도 프로세스")
    pause("자동 검증 실행 및 채점 결과 확인")
    print(f"> {sys.executable} test/verify_b5_2.py", flush=True)
    subprocess.run([sys.executable, "test/verify_b5_2.py"], check=True)
    banner("시연 완료")

try:
    main()
except KeyboardInterrupt:
    print("\n시연 종료")
    sys.exit(130)
finally:
    if terminal is not None:
        terminal.close()
PY_DEMO
