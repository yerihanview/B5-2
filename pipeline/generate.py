#!/usr/bin/env python3
"""B5-2 무인(Headless) 초안 생성 파이프라인.

린 에이전틱 방법론(META_GUIDE v3.5) Step 3 Mode B 구현체.
내부 작업 지시서(`docs/ORDER_SHEET.md`)와 미션 원문(`docs/MISSION.md`)을
코디세이 Public API에 주입해 문서·코드 초안을 만들고, 실행 메타데이터(모델·토큰·지연)를
`pipeline/runs/` 에 JSON으로 남긴다. 초안은 `pipeline/drafts/` 에만 쓰며,
사람이 검토·보정한 결과가 저장소의 공식 산출물이 된다.

사용:
    export CODY_API_KEY=...      # 키는 저장소에 절대 기록하지 않는다 (ADR-016)
    python3 pipeline/generate.py --task all
    python3 pipeline/generate.py --task readme --model claude-sonnet-4
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

API_BASE = os.environ.get("CODY_API_BASE", "https://copa.codyssey.kr/v1")
MODELS = ["claude-sonnet-4", "gpt-5.4-mini", "gpt-5.4"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAFTS = os.path.join(ROOT, "pipeline", "drafts")

COMMON_RULES = """
[절대 규칙]
- Python 3.10+ 표준 라이브러리만 전제로 쓴다. 네트워크·파일 영속성은 구현 범위가 아니다.
- `sorted()`, `list.sort()`, 그래프 전용 라이브러리(networkx/igraph/graphlib) 언급 시 "금지"로 명시한다.
- 문서의 수치는 실제로 실행해 확인한 값만 적는다. 확인하지 않은 값은 예시라고 밝힌다.
- 출력은 아래 형식만 사용한다. 인사말·요약·설명 문장을 덧붙이지 않는다.
- 파일 구분자는 정확히 다음 한 줄이다: === FILE: <상대경로> ===
- 각 파일 본문은 코드 펜스 없이 그대로 출력한다(펜스 금지).
- 한국어로 쓴다. 식별자·명령어·코드는 원문 그대로 둔다.
"""

TASKS = {
    "readme": (
        "README.md 초안을 생성하라.\n"
        "- 구성: 1) 미션 정보(요약·학습 목표·개발 환경/제약) 2) 수행 결과(산출물 표, 폴더 구조)\n"
        "  3) 개발 과정에서 추가로 결정한 사항 4) 한계 5) 미션 목표 충족 매트릭스 6) 실행 방법(REPL·demo·verify)\n"
        "- 실제 명령과 파일 경로만 쓴다: `python3 main.py`, `bash demo.sh`, `python3 test/verify_b5_2.py`\n"
        "- 표는 마크다운 파이프 표로, 요구사항과 구현 파일을 1:1로 연결한다.\n"
        "출력 파일: README.md"
    ),
    "demo_scenario": (
        "docs/DEMO_SCENARIO.md 초안을 생성하라.\n"
        "- 자동 시연(`bash demo.sh`, `--non-interactive`)과 수동 시연(터미널 직접 입력) 두 절차를 모두 담는다.\n"
        "- 수동 시연은 INIT → COMMIT → BRANCH/SWITCH → COMMIT → MERGE → LOG → PATH → ANCESTORS → SEARCH → DIFF → BENCHMARK 순서.\n"
        "- 각 단계마다 '무엇을 확인하는가(검증 포인트)'를 한 줄씩 적는다.\n"
        "- 존재하지 않는 hash를 단정하지 말고 <hash> 자리표시자를 쓴다.\n"
        "출력 파일: docs/DEMO_SCENARIO.md"
    ),
    "diff_module": (
        "minigit/diff.py 초안을 생성하라.\n"
        "- 두 텍스트 파일을 줄 단위로 비교해 공통(' ')/삭제('-')/추가('+')를 구분 출력한다.\n"
        "- 표준 `difflib`을 쓰지 말고 LCS 동적 계획법을 직접 구현한다(공통 접두·접미 절단 포함).\n"
        "- 입력이 매우 큰 경우(셀 수 상한 초과)의 근사 처리와 그 사실 표시를 포함한다.\n"
        "- 공개 함수: read_text_lines, diff_lines, summarize, format_diff, diff_files.\n"
        "- `sorted()`/`.sort()` 호출 금지, docstring 포함.\n"
        "출력 파일: minigit/diff.py"
    ),
    "submission": (
        "docs/SUBMISSION.md 초안을 생성하라.\n"
        "- 제출 서약(직접 구현·표준 정렬 API 미사용·API 키 미포함), 산출물 링크 표, 검증 결과 재현 명령 3줄.\n"
        "- 제출자: 우광택 (@yerihanview), 저장소: https://github.com/yerihanview/B5-2\n"
        "출력 파일: docs/SUBMISSION.md"
    ),
}


def call_api(prompt: str, model: str, max_tokens: int = 8000) -> tuple[str, dict]:
    """코디세이 API 한 번 호출. 키는 환경변수에서만 읽는다."""
    key = os.environ.get("CODY_API_KEY", "")
    if not key:
        raise SystemExit("CODY_API_KEY 환경변수가 필요합니다. 키는 저장소에 기록하지 마세요.")
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{API_BASE}/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.time()
    with urllib.request.urlopen(request, timeout=300) as response:
        payload = json.loads(response.read().decode("utf-8"))
    elapsed = round(time.time() - started, 2)
    text = payload["choices"][0]["message"]["content"]
    meta = {
        "model": payload.get("model", model),
        "latency_s": elapsed,
        "usage": payload.get("usage", {}),
        "finish_reason": payload["choices"][0].get("finish_reason"),
    }
    return text, meta


def call_with_fallback(prompt: str, max_tokens: int = 8000, model: str | None = None) -> tuple[str, dict]:
    """주력 모델 → 대체 모델 순으로 재시도한다."""
    candidates = [model] if model else MODELS
    last_error = "unknown"
    for name in candidates:
        for attempt in range(1, 4):
            try:
                text, meta = call_api(prompt, name, max_tokens)
                meta["attempt"] = attempt
                return text, meta
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                last_error = f"{name} HTTP {error.code}: {detail}"
                if error.code in (401, 403):
                    raise SystemExit(f"인증 실패: {last_error}")
                time.sleep(min(2 ** attempt, 8))
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as error:
                last_error = f"{name} {type(error).__name__}: {error}"
                time.sleep(min(2 ** attempt, 8))
    raise SystemExit(f"모든 모델 호출 실패: {last_error}")


def parse_files(text: str) -> dict[str, str]:
    """`=== FILE: path ===` 구분자로 초안 파일을 분리하고 코드 펜스를 제거한다."""
    parts = re.split(r"^===\s*FILE:\s*(.+?)\s*===\s*$", text, flags=re.MULTILINE)
    files: dict[str, str] = {}
    for index in range(1, len(parts) - 1, 2):
        path = parts[index].strip().strip("`")
        body = parts[index + 1].strip("\n")
        body = re.sub(r"^```[a-zA-Z]*\n", "", body)
        body = re.sub(r"\n```\s*$", "", body)
        files[path] = body.rstrip() + "\n"
    return files


def write_drafts(files: dict[str, str], task: str) -> list[str]:
    """초안을 pipeline/drafts/<task>/ 아래에만 쓴다(공식 산출물을 덮어쓰지 않는다)."""
    written: list[str] = []
    for path, content in files.items():
        if ".." in path or path.startswith("/"):
            raise SystemExit(f"비정상 경로 거부: {path}")
        target = os.path.join(DRAFTS, task, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        written.append(os.path.relpath(target, ROOT))
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="B5-2 무인 초안 생성 파이프라인")
    parser.add_argument("--task", default="all", choices=["all", *TASKS.keys()])
    parser.add_argument("--max-tokens", type=int, default=8000)
    parser.add_argument("--model", default=None, help="주력 모델 강제 지정(기본: claude-sonnet-4)")
    args = parser.parse_args()

    with open(os.path.join(ROOT, "docs", "ORDER_SHEET.md"), encoding="utf-8") as handle:
        order_sheet = handle.read()
    with open(os.path.join(ROOT, "docs", "MISSION.md"), encoding="utf-8") as handle:
        mission = handle.read()

    selected = list(TASKS) if args.task == "all" else [args.task]
    runs = []
    for name in selected:
        prompt = (
            "너는 코디세이 부트캠프 미션의 수석 엔지니어다. 아래 미션 원문과 내부 작업 지시서(ORDER_SHEET)를 "
            "100% 준수해 지정된 초안만 생성하라.\n\n"
            f"{COMMON_RULES}\n\n[MISSION]\n{mission}\n\n[ORDER_SHEET]\n{order_sheet}\n\n"
            f"[이번 작업]\n{TASKS[name]}"
        )
        text, meta = call_with_fallback(prompt, args.max_tokens, args.model)
        files = parse_files(text)
        if not files:
            raise SystemExit(f"[{name}] 파일 구획자를 찾지 못했습니다. 원문 앞부분: {text[:300]}")
        written = write_drafts(files, name)
        meta.update({"task": name, "drafts": written})
        runs.append(meta)
        print(
            f"✔ {name}: {', '.join(written)} ({meta['model']}, {meta['latency_s']}s, "
            f"{meta['usage'].get('completion_tokens', '?')} completion tokens)"
        )

    os.makedirs(os.path.join(ROOT, "pipeline", "runs"), exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = os.path.join(ROOT, "pipeline", "runs", f"generate_{stamp}.json")
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(
            {"generated_at": stamp, "api_base": API_BASE, "runs": runs},
            handle,
            ensure_ascii=False,
            indent=2,
        )
    print(f"실행 메타데이터 기록: {os.path.relpath(output, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
