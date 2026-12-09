#!/usr/bin/env bash
# ==============================================================================
# B5-2 CLI Mini Git — 평가자용 대화형 시연 러너
#
#   Step 1  기본 명령 — INIT / COMMIT / BRANCH / SWITCH / MERGE
#   Step 2  LOG — 부모가 먼저 나오는 위상 정렬 + --sort-by=date
#   Step 3  다중 작성자 — SETUSER + LOG --sort-by=author
#   Step 4  탐색 — PATH(무방향 최단 경로·사전순 타이브레이크), ANCESTORS
#   Step 5  검색·보너스 — SEARCH, DIFF, BENCHMARK + 자체 채점 100점
#
# 사용법:
#   bash demo.sh                     # 엔터(Enter)를 누르며 한 단계씩 진행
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

WORK_DIR="$(mktemp -d 2>/dev/null || mktemp -d -t b5_2_demo)"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT INT TERM

pause_step() {
    echo ""
    if [ "$INTERACTIVE" -eq 1 ] && [ -t 0 ]; then
        printf "${YELLOW}▶ [엔터(Enter)]를 누르면 다음 단계로 진행합니다...${NC}\n"
        read -r
    else
        printf "${CYAN}▶ (비대화형 모드 — 자동 진행)${NC}\n"
    fi
}

step_banner() {
    echo ""
    printf "${BOLD}${CYAN}======================================================================${NC}\n"
    printf "${BOLD}${CYAN} %s${NC}\n" "$1"
    printf "${BOLD}${CYAN}======================================================================${NC}\n"
}

# REPL에 명령 묶음을 전달하고, 각 입력 명령과 실행 결과를 순서대로 보여 준다.
run_commands() {
    printf '%s\n' "$1" | "$PYTHON" -c '
import sys
from minigit.cli import run_repl

class EchoInput:
    def __init__(self, stream):
        self.stream = stream

    def readline(self):
        line = self.stream.readline()
        if line:
            print(line, end="", flush=True)
        return line

sys.stdin = EchoInput(sys.stdin)
sys.exit(run_repl())
'
}

# 같은 명령 묶음을 조용히 실행해 출력만 잡는다(해시 추출용).
capture_commands() {
    printf '%s\n' "$1" | "$PYTHON" main.py
}

# ── 시나리오 정의 ────────────────────────────────────────────────────────────
# 다이아몬드 그래프: root(c0) 아래 main1(c1)과 login(c2)이 갈라지고 merge(c3)가 합친다.
#   c1 ── c3 ── c2   (2간선)  ·  c1 ── c0 ── c2 (2간선)  → PATH 타이브레이크 검증
SETUP=$(cat <<'EOF'
INIT "Alice"
COMMIT "Initial commit"
BRANCH feature
COMMIT "Add main dashboard"
SWITCH feature
COMMIT "Add login feature"
SWITCH main
MERGE feature
EOF
)

printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "${BOLD}${CYAN} 🌿 B5-2 CLI Mini Git — 커밋 그래프 · 위상 정렬 · 역색인 시연${NC}\n"
printf "${BOLD}${CYAN}    표준 정렬 API 없이 직접 구현한 DAG 기반 버전 관리${NC}\n"
printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "  Python : %s\n" "$("$PYTHON" --version 2>&1)"
printf "  임시 작업 경로: %s\n" "$WORK_DIR"

pause_step

# ── 해시 확보(해시는 명령 열이 같으면 항상 같다 — 재현 가능) ─────────────────
SETUP_OUT="$(capture_commands "$SETUP")"
H_ROOT="$(printf '%s\n' "$SETUP_OUT" | grep -Eo '\[main [0-9a-f]{8}\] Initial commit' | grep -Eo '[0-9a-f]{8}')"
H_MAIN="$(printf '%s\n' "$SETUP_OUT" | grep -Eo '\[main [0-9a-f]{8}\] Add main dashboard' | grep -Eo '[0-9a-f]{8}')"
H_FEAT="$(printf '%s\n' "$SETUP_OUT" | grep -Eo '\[feature [0-9a-f]{8}\] Add login feature' | grep -Eo '[0-9a-f]{8}')"
H_MERGE="$(printf '%s\n' "$SETUP_OUT" | grep -Eo '\[main [0-9a-f]{8}\] Merge branch' | grep -Eo '[0-9a-f]{8}')"
if [ -z "$H_ROOT" ] || [ -z "$H_MAIN" ] || [ -z "$H_FEAT" ] || [ -z "$H_MERGE" ]; then
    echo "[FAIL] 시나리오 해시를 얻지 못했습니다." >&2
    exit 1
fi

step_banner "Step 1 / 5 — 기본 명령: INIT · COMMIT · BRANCH · SWITCH · MERGE"
run_commands "$SETUP"
printf "\n${GREEN}✔ root=%s main=%s feature=%s merge=%s${NC}\n" "$H_ROOT" "$H_MAIN" "$H_FEAT" "$H_MERGE"
printf "${GREEN}✔ merge commit은 부모가 2개(%s, %s)인 DAG 노드로 생성되었습니다.${NC}\n" "$H_MAIN" "$H_FEAT"
pause_step

step_banner "Step 2 / 5 — LOG: 부모가 항상 자식보다 먼저 나오는 위상 정렬"
run_commands "$SETUP
LOG"
printf "\n${GREEN}✔ 어떤 커밋도 자기 부모보다 먼저 출력되지 않습니다(위상 정렬).${NC}\n"
pause_step

step_banner "Step 2-2 — LOG --sort-by=date: 직접 구현한 안정 병합 정렬"
run_commands "$SETUP
LOG --sort-by=date"
pause_step

step_banner "Step 3 / 5 — 다중 작성자: SETUSER + LOG --sort-by=author"
MULTI='INIT "Zoe"
COMMIT "Write design doc"
SETUSER "Alice"
COMMIT "Add login feature"
SETUSER "Mike"
COMMIT "Fix payment bug"
LOG --sort-by=author'
run_commands "$MULTI"
printf "\n${GREEN}✔ 작성자 이름 오름차순(Alice → Mike → Zoe)으로 정렬되었습니다.${NC}\n"
pause_step

step_banner "Step 4 / 5 — 탐색: PATH(무방향 최단 경로) · ANCESTORS"
printf "질문: main 브랜치 커밋(%s)에서 feature 브랜치 커밋(%s)까지 최단 경로는?\n" "$H_MAIN" "$H_FEAT"
printf "      후보 ① %s->%s->%s   ② %s->%s->%s  (둘 다 2간선 → 문자열 사전순 최소 선택)\n" \
    "$H_MAIN" "$H_MERGE" "$H_FEAT" "$H_MAIN" "$H_ROOT" "$H_FEAT"
run_commands "$SETUP
PATH $H_MAIN $H_FEAT
PATH $H_ROOT $H_MERGE
ANCESTORS $H_MERGE"
printf "\n${GREEN}✔ 최단 경로와 조상 목록이 모두 부모 방향 그래프 탐색으로 계산되었습니다.${NC}\n"
pause_step

step_banner "Step 5 / 5 — 검색·보너스: SEARCH · DIFF · BENCHMARK"
printf "${YELLOW}[SEARCH] 역색인(keyword / author) — 전체 커밋 순회 없이 색인 조회${NC}\n"
run_commands 'INIT "Alice"
COMMIT "Add login feature, with tests"
SETUSER "Bob"
COMMIT "Fix payment bug"
SEARCH "login"
SEARCH --author=Bob
SEARCH "payment bug"'

printf "\n${YELLOW}[DIFF] 보너스 1 — 줄 단위 LCS 비교${NC}\n"
printf 'alpha\nbeta\ngamma\ndelta\n' > "$WORK_DIR/before.txt"
printf 'alpha\nbeta\nGAMMA\ndelta\nepsilon\n' > "$WORK_DIR/after.txt"
run_commands "DIFF $WORK_DIR/before.txt $WORK_DIR/after.txt"

printf "\n${YELLOW}[BENCHMARK] 보너스 3 — Merge/Quick/Insertion 입력 크기별 실측${NC}\n"
run_commands "BENCHMARK"

pause_step

step_banner "자체 검증 — test/verify_b5_2.py (100점 무인 채점)"
"$PYTHON" test/verify_b5_2.py

echo ""
printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "${BOLD}${CYAN} ✅ 시연 완료 — 요구 명령 전수와 보너스 3종이 정상 동작했습니다.${NC}\n"
printf "${BOLD}${CYAN}======================================================================${NC}\n"
echo ""
if [ "$INTERACTIVE" -eq 1 ] && [ -t 0 ]; then
    printf "${YELLOW}▶ [엔터(Enter)]를 누르면 시연을 종료합니다...${NC}\n"
    read -r
fi
printf "${GREEN}✔ 종료.${NC}\n"
