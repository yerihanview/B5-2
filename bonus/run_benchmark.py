#!/usr/bin/env python3
"""보너스 3 — 정렬 알고리즘 성능 비교 실측 러너.

`BENCHMARK` 명령과 같은 측정 코드(`minigit/benchmark.py`)를 사용해
날짜 기준·작성자 기준 실측을 수행하고 `docs/bonus/SORT_BENCHMARK.md`를 다시 쓴다.

실행:
    python3 bonus/run_benchmark.py
"""

from __future__ import annotations

import os
import platform
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from minigit import benchmark  # noqa: E402

OUTPUT = os.path.join(ROOT, "docs", "bonus", "SORT_BENCHMARK.md")


def build_document() -> str:
    """실측을 수행하고 마크다운 문서 본문을 만든다."""
    rounds = 3
    date_rows = benchmark.run_benchmark(rounds=rounds, key="date")
    author_rows = benchmark.run_benchmark(rounds=rounds, key="author")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "# 보너스 3 — 정렬 알고리즘 성능 비교 (실측)",
        "",
        "> 이 문서의 모든 수치는 `python3 bonus/run_benchmark.py`를 실행해 측정한 값이다.",
        "> 측정 코드는 `minigit/benchmark.py`이며, CLI `BENCHMARK` 명령과 같은 함수를 쓴다.",
        "",
        "## 1. 측정 조건",
        "",
        "| 항목 | 값 |",
        "|---|---|",
        f"| 측정 시각 | {now} (KST) |",
        f"| Python | {platform.python_version()} |",
        f"| 실행 환경 | {platform.system()} {platform.machine()} |",
        f"| 입력 데이터 | 합성 커밋 레코드(작성자 6종, hash·timestamp 무작위, 고정 시드 20261202) |",
        f"| 측정 방법 | `time.perf_counter()`, 각 조합 {rounds}회 실행 중 최선값 |",
        f"| 삽입 정렬 상한 | n ≤ {benchmark.INSERTION_LIMIT} (그보다 큰 입력은 O(n²)라 측정 제외) |",
        "",
        "알고리즘은 모두 `minigit/sorting.py`에 직접 구현되어 있다. 표준 정렬 API는 쓰지 않는다.",
        "",
        "| 알고리즘 | 평균 | 최악 | 추가 공간 | 안정성 |",
        "|---|---|---|---|---|",
        "| MergeSort | O(n log n) | O(n log n) | O(n) | 안정 |",
        "| QuickSort(중앙값 피벗·작은 구간 삽입 정렬) | O(n log n) | O(n²) | O(log n) | 불안정 |",
        "| InsertionSort | O(n²) | O(n²) | O(1) | 안정 |",
        "",
        "## 2. 날짜(timestamp) 기준 정렬",
        "",
        benchmark.render_markdown(date_rows, key="date", rounds=rounds),
        "",
        "## 3. 작성자(author) 기준 정렬",
        "",
        benchmark.render_markdown(author_rows, key="author", rounds=rounds),
        "",
        "## 4. 해석",
        "",
        "1. **작은 입력(n ≤ 500)에서는 차이가 작다.** 삽입 정렬도 수 밀리초 이내이며,",
        "   상수 계수가 작아 오히려 병합 정렬보다 빠른 구간이 있다.",
        "2. **n이 커질수록 O(n²)의 비용이 지배한다.** 삽입 정렬은 n=2000에서 병합 정렬의",
        "   수십 배, n=4000에서는 측정을 포기할 수준으로 느려진다(표의 배율 참조).",
        "3. **QuickSort가 MergeSort보다 빠른 이유는 상수 계수다.** 추가 배열을 만들지 않고",
        "   제자리에서 교환하며, 작은 구간을 삽입 정렬로 마감해 함수 호출 비용을 줄였다.",
        "   대신 최악 O(n²)과 불안정 정렬이라는 대가가 있다.",
        "4. **안정성이 필요한 곳에는 MergeSort를 쓴다.** `LOG --sort-by=date|author`는",
        "   동률 커밋의 순서가 실행마다 달라지면 안 되므로 안정 정렬인 MergeSort를 기본으로 쓴다.",
        "   (동률은 timestamp → hash 순으로 추가 비교해 결정적으로 만든다.)",
        "",
        "## 5. 재현 명령",
        "",
        "```bash",
        "python3 bonus/run_benchmark.py   # 이 문서를 다시 생성",
        "python3 main.py                  # REPL에서 BENCHMARK 입력",
        "```",
        "",
        "_생성 시각: " + now + "_",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    document = build_document()
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    print(f"✔ 실측 문서 생성: {os.path.relpath(OUTPUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
