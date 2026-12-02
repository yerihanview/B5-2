"""정렬 알고리즘 직접 구현 (표준 정렬 API 사용 금지).

미션 제약상 `sorted()`와 `list.sort()`를 쓸 수 없으므로 아래 세 알고리즘을
직접 구현한다. 모든 함수는 비교 함수(comparator)를 인자로 받아 "비교 기준 전환"
(날짜 기준 / 작성자 기준)을 지원한다.

비교 함수 규약
    cmp(a, b) < 0  → a가 b보다 앞선다
    cmp(a, b) == 0 → 두 원소의 순서가 같다(안정 정렬은 이때 입력 순서를 유지)
    cmp(a, b) > 0  → a가 b보다 뒤선다

복잡도 요약
    merge_sort      O(n log n) 최선·평균·최악, 추가 공간 O(n), **안정 정렬**
    quick_sort      평균 O(n log n), 최악 O(n²), 제자리 정렬, 불안정
    insertion_sort  O(n) 최선, O(n²) 평균·최악, 제자리 정렬, 안정
"""

from __future__ import annotations

from typing import Callable, Iterable, Sequence, TypeVar

T = TypeVar("T")

Comparator = Callable[[T, T], int]


def merge_sort(items: Iterable[T], cmp: Comparator[T]) -> list[T]:
    """안정 병합 정렬(Stable Merge Sort).

    리스트를 절반으로 나누어 각각 정렬한 뒤 병합한다. 병합 단계에서 왼쪽 원소를
    먼저 꺼내므로(같으면 왼쪽 우선) 동률 원소의 원래 순서가 보존된다.
    """
    data = list(items)
    if len(data) <= 1:
        return data
    buffer: list[T] = [None] * len(data)  # type: ignore[list-item]
    _merge_sort_range(data, buffer, 0, len(data) - 1, cmp)
    return data


def _merge_sort_range(data: list[T], buffer: list[T], lo: int, hi: int, cmp: Comparator[T]) -> None:
    """[lo, hi] 구간을 재귀적으로 정렬한다."""
    if lo >= hi:
        return
    mid = (lo + hi) // 2
    _merge_sort_range(data, buffer, lo, mid, cmp)
    _merge_sort_range(data, buffer, mid + 1, hi, cmp)
    _merge(data, buffer, lo, mid, hi, cmp)


def _merge(data: list[T], buffer: list[T], lo: int, mid: int, hi: int, cmp: Comparator[T]) -> None:
    """정렬된 두 구간 [lo, mid], [mid+1, hi]를 하나로 병합한다."""
    left = lo
    right = mid + 1
    write = lo
    while left <= mid and right <= hi:
        # 같은 값이면 왼쪽을 먼저 → 안정성 보존
        if cmp(data[right], data[left]) < 0:
            buffer[write] = data[right]
            right += 1
        else:
            buffer[write] = data[left]
            left += 1
        write += 1
    while left <= mid:
        buffer[write] = data[left]
        left += 1
        write += 1
    while right <= hi:
        buffer[write] = data[right]
        right += 1
        write += 1
    for index in range(lo, hi + 1):
        data[index] = buffer[index]


def insertion_sort(items: Iterable[T], cmp: Comparator[T]) -> list[T]:
    """삽입 정렬. 입력이 거의 정렬되어 있으면 O(n)에 가깝다(안정 정렬)."""
    data = list(items)
    for i in range(1, len(data)):
        current = data[i]
        j = i - 1
        while j >= 0 and cmp(data[j], current) > 0:
            data[j + 1] = data[j]
            j -= 1
        data[j + 1] = current
    return data


def quick_sort(items: Iterable[T], cmp: Comparator[T]) -> list[T]:
    """퀵 정렬(Hoare 분할, 중앙값 피벗, 작은 구간은 삽입 정렬).

    재귀 대신 명시적 스택을 써서 입력이 이미 정렬된 최악 상황에서도
    파이썬 재귀 한도에 걸리지 않는다. 안정 정렬이 아니다.
    """
    data = list(items)
    if len(data) <= 1:
        return data
    stack: list[tuple[int, int]] = [(0, len(data) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        if hi - lo < 16:  # 작은 구간은 삽입 정렬로 마감(상수 계수 절감)
            _insertion_sort_range(data, lo, hi, cmp)
            continue
        mid = (lo + hi) // 2
        pivot = _median_of_three(data, lo, mid, hi, cmp)
        left = lo
        right = hi
        while left <= right:
            while cmp(data[left], pivot) < 0:
                left += 1
            while cmp(data[right], pivot) > 0:
                right -= 1
            if left <= right:
                data[left], data[right] = data[right], data[left]
                left += 1
                right -= 1
        # 분할 후 [lo, right]와 [left, hi]가 남는다. 두 구간을 스택에 넣는다.
        stack.append((lo, right))
        stack.append((left, hi))
    return data


def _median_of_three(data: Sequence[T], lo: int, mid: int, hi: int, cmp: Comparator[T]) -> T:
    """세 후보 중 중앙값을 고른다(정렬된 입력에서 편향을 줄인다)."""
    a, b, c = data[lo], data[mid], data[hi]
    if cmp(a, b) < 0:
        if cmp(b, c) < 0:
            return b
        return c if cmp(a, c) < 0 else a
    if cmp(a, c) < 0:
        return a
    return c if cmp(b, c) < 0 else b


def _insertion_sort_range(data: list[T], lo: int, hi: int, cmp: Comparator[T]) -> None:
    """data[lo..hi] 구간만 삽입 정렬한다(퀵 정렬 마감용)."""
    for i in range(lo + 1, hi + 1):
        current = data[i]
        j = i - 1
        while j >= lo and cmp(data[j], current) > 0:
            data[j + 1] = data[j]
            j -= 1
        data[j + 1] = current


def is_sorted(items: Sequence[T], cmp: Comparator[T]) -> bool:
    """정렬 결과 검증용: 모든 인접 원소가 비내림차순인지 확인한다."""
    for i in range(1, len(items)):
        if cmp(items[i - 1], items[i]) > 0:
            return False
    return True


def compare_by_date(a, b) -> int:
    """날짜 기준 비교: timestamp 오름차순, 동률이면 hash 오름차순."""
    if a.timestamp < b.timestamp:
        return -1
    if a.timestamp > b.timestamp:
        return 1
    return compare_hash(a, b)


def compare_by_author(a, b) -> int:
    """작성자 기준 비교: author(대소문자 무시) 오름차순, 동률이면 날짜·hash 순."""
    left = a.author.lower()
    right = b.author.lower()
    if left < right:
        return -1
    if left > right:
        return 1
    return compare_by_date(a, b)


def compare_hash(a, b) -> int:
    """hash 문자열 오름차순 비교(최종 타이브레이커)."""
    if a.hash < b.hash:
        return -1
    if a.hash > b.hash:
        return 1
    return 0
