"""정렬 알고리즘 성능 실측(벤치마크).

보너스 과제 3. 같은 데이터에 대해 직접 구현한 세 정렬(Merge/Quick/Insertion)을
입력 크기별로 실행해 걸린 시간을 비교한다. 측정은 `time.perf_counter()`로 하며,
노이즈를 줄이기 위해 여러 회 실행한 뒤 가장 빠른 값을 기록한다(최선값).

정확성 검증은 표준 정렬 API 없이 두 가지로 한다.
    1. `is_sorted`로 인접 원소의 비내림차순 확인
    2. hash별 등장 횟수(멀티셋)가 원본과 같은지 확인
"""

from __future__ import annotations

import random
import time
from typing import Callable, Dict, List, Sequence, Tuple

from .commit import Commit
from .sorting import (
    compare_by_author,
    compare_by_date,
    insertion_sort,
    is_sorted,
    merge_sort,
    quick_sort,
)

#: 기본 입력 크기
DEFAULT_SIZES: Tuple[int, ...] = (100, 500, 1000, 2000, 4000)

#: 삽입 정렬은 O(n²)이므로 이 크기를 넘으면 측정에서 제외한다.
INSERTION_LIMIT = 4000

ALGORITHMS: Tuple[Tuple[str, Callable], ...] = (
    ("MergeSort", merge_sort),
    ("QuickSort", quick_sort),
    ("InsertionSort", insertion_sort),
)

AUTHORS = ("Alice", "Bob", "Carol", "Dave", "Erin", "Frank")


def build_records(count: int, seed: int = 20261202) -> List[Commit]:
    """벤치마크용 합성 커밋 레코드를 만든다(고정 시드 → 재현 가능)."""
    rng = random.Random(seed)
    records: List[Commit] = []
    for index in range(count):
        author = AUTHORS[rng.randrange(len(AUTHORS))]
        # timestamp는 무작위 간격으로 흩뿌려 날짜 정렬이 의미를 갖게 한다.
        timestamp = 1_700_000_000 + rng.randrange(0, 10_000_000)
        records.append(
            Commit(
                hash=f"{rng.randrange(16 ** 8):08x}",
                message=f"synthetic commit {index}",
                author=author,
                timestamp=float(timestamp),
                parents=(),
            )
        )
    return records


def _shuffle(records: Sequence[Commit], seed: int) -> List[Commit]:
    """Fisher–Yates 셔플(표준 라이브러리의 정렬/셔플 API 없이 구현)."""
    rng = random.Random(seed)
    data = list(records)
    for i in range(len(data) - 1, 0, -1):
        j = rng.randrange(i + 1)
        data[i], data[j] = data[j], data[i]
    return data


def _multiset_ok(original: Sequence[Commit], result: Sequence[Commit]) -> bool:
    """정렬 결과가 원본과 같은 원소 집합(멀티셋)인지 확인한다."""
    if len(original) != len(result):
        return False
    counts: Dict[str, int] = {}
    for item in original:
        counts[item.hash] = counts.get(item.hash, 0) + 1
    for item in result:
        remaining = counts.get(item.hash, 0)
        if remaining <= 0:
            return False
        counts[item.hash] = remaining - 1
    return True


def measure(
    algorithm: Callable,
    data: List[Commit],
    comparator: Callable,
    rounds: int = 3,
) -> float:
    """한 알고리즘을 `rounds`회 실행해 가장 빠른 소요 시간(초)을 돌려준다."""
    best = None
    for _ in range(rounds):
        started = time.perf_counter()
        result = algorithm(data, comparator)
        elapsed = time.perf_counter() - started
        if not is_sorted(result, comparator) or not _multiset_ok(data, result):
            raise RuntimeError(f"{algorithm.__name__} 정렬 결과가 올바르지 않습니다")
        if best is None or elapsed < best:
            best = elapsed
    return best if best is not None else 0.0


def run_benchmark(
    sizes: Sequence[int] = DEFAULT_SIZES,
    rounds: int = 3,
    key: str = "date",
    seed: int = 20261202,
) -> List[Dict[str, object]]:
    """크기 × 알고리즘 조합을 실측해 행 목록으로 돌려준다."""
    comparator = compare_by_date if key == "date" else compare_by_author
    rows: List[Dict[str, object]] = []
    for size in sizes:
        source = build_records(size, seed)
        shuffled = _shuffle(source, seed + size)
        for name, algorithm in ALGORITHMS:
            if name == "InsertionSort" and size > INSERTION_LIMIT:
                rows.append({"algorithm": name, "n": size, "seconds": None, "skipped": True})
                continue
            seconds = measure(algorithm, shuffled, comparator, rounds)
            rows.append({"algorithm": name, "n": size, "seconds": seconds, "skipped": False})
    return rows


def format_seconds(seconds: float) -> str:
    """초 단위 시간을 읽기 좋은 단위로 바꾼다."""
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.0f} µs"
    if seconds < 1.0:
        return f"{seconds * 1000:.2f} ms"
    return f"{seconds:.3f} s"


def render_table(rows: Sequence[Dict[str, object]], key: str = "date") -> str:
    """실측 결과를 고정폭 표로 렌더링한다."""
    label = "timestamp" if key == "date" else "author"
    lines = [
        f"Sorting benchmark (key={label}, best of rounds)",
        f"{'Algorithm':<14}{'n':>8}{'time':>14}{'vs MergeSort':>16}",
        "-" * 52,
    ]
    # 각 크기의 MergeSort 기준 시간을 상대 비교 기준으로 삼는다.
    baseline: Dict[int, float] = {}
    for row in rows:
        if row["algorithm"] == "MergeSort" and row["seconds"] is not None:
            baseline[int(row["n"])] = float(row["seconds"])  # type: ignore[arg-type]
    for row in rows:
        size = int(row["n"])  # type: ignore[arg-type]
        if row["skipped"]:
            lines.append(f"{row['algorithm']:<14}{size:>8}{'skipped':>14}{'-':>16}")
            continue
        seconds = float(row["seconds"])  # type: ignore[arg-type]
        base = baseline.get(size)
        ratio = f"x{seconds / base:.1f}" if base else "-"
        lines.append(f"{row['algorithm']:<14}{size:>8}{format_seconds(seconds):>14}{ratio:>16}")
    return "\n".join(lines)


def render_markdown(rows: Sequence[Dict[str, object]], key: str = "date", rounds: int = 3) -> str:
    """실측 결과를 마크다운 표로 만든다(docs/bonus 기록용)."""
    label = "timestamp(날짜)" if key == "date" else "author(작성자)"
    lines = [
        f"### 정렬 기준: {label} · 각 측정 {rounds}회 중 최선값",
        "",
        "| 알고리즘 | n | 실행 시간 | MergeSort 대비 |",
        "|---|---:|---:|---:|",
    ]
    baseline: Dict[int, float] = {}
    for row in rows:
        if row["algorithm"] == "MergeSort" and row["seconds"] is not None:
            baseline[int(row["n"])] = float(row["seconds"])  # type: ignore[arg-type]
    for row in rows:
        size = int(row["n"])  # type: ignore[arg-type]
        if row["skipped"]:
            lines.append(f"| {row['algorithm']} | {size} | 측정 제외(O(n²)) | - |")
            continue
        seconds = float(row["seconds"])  # type: ignore[arg-type]
        base = baseline.get(size)
        ratio = f"×{seconds / base:.1f}" if base else "-"
        lines.append(f"| {row['algorithm']} | {size} | {format_seconds(seconds)} | {ratio} |")
    return "\n".join(lines)
