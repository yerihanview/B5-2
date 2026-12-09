#!/usr/bin/env bash
# ==============================================================================
# B5-2 CLI Mini Git — 연속 저장소 대화형 시연 러너
#
#   Step 1  기본 명령 — INIT / COMMIT / BRANCH / SWITCH / MERGE
#   Step 2  LOG — 부모가 먼저 나오는 위상 정렬 + --sort-by=date
#   Step 3  다중 작성자 — SETUSER + LOG --sort-by=author
#   Step 4  탐색 — PATH(무방향 최단 경로·사전순 타이브레이크), ANCESTORS
#   Step 5  검색·보너스 — SEARCH, DIFF, BENCHMARK + 자체 채점 100점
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

repo = Repository()
terminal = None
if sys.argv[1] == "1":
    try:
        terminal = open("/dev/tty", "r")
    except OSError:
        pass

def pause():
    if terminal is not None:
        print("\n▶ [Enter] 다음 명령 실행", flush=True)
        if not terminal.readline():
            raise SystemExit(0)

def banner(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70, flush=True)

def run(number, command):
    pause()
    print(f"\n[{number}] mini-git> {command}", flush=True)
    result = execute(repo, split_command(command))
    if result:
        print(result, flush=True)
    return repo.head_hash()

def main():
    banner("B5-2 CLI Mini Git — 하나의 저장소로 연속 시연")
    print(f"Python: {sys.version.split()[0]}")

    banner("Step 1 / 5 — 기본 명령")
    run("1-1", 'INIT "Alice"')
    root = run("1-2", 'COMMIT "Initial commit"')
    run("1-3", "BRANCH feature")
    dashboard = run("1-4", 'COMMIT "Add main dashboard"')
    run("1-5", "SWITCH feature")
    login = run("1-6", 'COMMIT "Add login feature"')
    run("1-7", "SWITCH main")
    merge = run("1-8", "MERGE feature")
    print(f"\nroot={root} dashboard={dashboard} login={login} merge={merge}")

    banner("Step 2 / 5 — LOG: 동일 DAG의 위상 정렬 및 날짜 정렬")
    run("2-1", "LOG")
    run("2-2", "LOG --sort-by=date")

    banner("Step 3 / 5 — 다중 작성자: 기존 DAG 확장")
    run("3-1", 'SETUSER "Zoe"')
    run("3-2", 'COMMIT "Write design doc"')
    run("3-3", 'SETUSER "Bob"')
    run("3-4", 'COMMIT "Fix payment bug"')
    run("3-5", "LOG --sort-by=author")

    banner("Step 4 / 5 — PATH 및 ANCESTORS")
    print(f"최단 경로 후보: {dashboard}->{merge}->{login}")
    print(f"             {dashboard}->{root}->{login}")
    run("4-1", f"PATH {dashboard} {login}")
    run("4-2", f"PATH {root} {merge}")
    run("4-3", f"ANCESTORS {merge}")

    banner("Step 5 / 5 — 기존 커밋의 역색인 검색")
    run("5-1", 'SEARCH "login"')
    run("5-2", "SEARCH --author=Bob")
    run("5-3", 'SEARCH "payment bug"')

    banner("보너스 시연")
    with tempfile.TemporaryDirectory(prefix="b5_2_demo_") as work:
        before = Path(work) / "before.txt"
        after = Path(work) / "after.txt"
        before.write_text("alpha\nbeta\ngamma\ndelta\n", encoding="utf-8")
        after.write_text("alpha\nbeta\nGAMMA\ndelta\nepsilon\n", encoding="utf-8")
        run("B-1", f"DIFF {json.dumps(str(before))} {json.dumps(str(after))}")
        run("B-2", "BENCHMARK")

    banner("자체 검증 — 별도 프로세스")
    pause()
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
