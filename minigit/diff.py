"""두 텍스트 파일의 줄 단위 비교(diff).

보너스 과제 1. `difflib` 같은 표준 비교 모듈에 기대지 않고 LCS(Longest Common
Subsequence) 동적 계획법으로 직접 구현한다. 공통 접두·접미 줄을 먼저 잘라낸 뒤
가운데 구간에만 DP를 적용하므로 실제 파일에서 메모리·시간을 크게 줄인다.

출력 규칙
    ' ' 공통 줄, '-' 앞 파일에만 있는 줄, '+' 뒤 파일에만 있는 줄
"""

from __future__ import annotations

from typing import List, Tuple

#: DP 표 크기 상한(셀 수). 넘으면 접두·접미 절단만 적용하는 근사 모드로 전환한다.
MAX_DP_CELLS = 4_000_000

Op = Tuple[str, str]


def read_text_lines(path: str) -> List[str]:
    """텍스트 파일을 줄 단위로 읽는다(줄바꿈 문자는 제거, UTF-8 오류는 대체)."""
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    return text.splitlines()


def _trim_common(seq_a: List[str], seq_b: List[str]) -> Tuple[int, int, int, int]:
    """앞·뒤에서 공통된 줄을 제외한 가운데 구간의 경계를 구한다.

    Returns:
        (a_start, a_end, b_start, b_end) — 파이썬 슬라이스처럼 end는 배타.
    """
    a_start = 0
    b_start = 0
    len_a = len(seq_a)
    len_b = len(seq_b)
    while a_start < len_a and b_start < len_b and seq_a[a_start] == seq_b[b_start]:
        a_start += 1
        b_start += 1
    a_end = len_a
    b_end = len_b
    while a_end > a_start and b_end > b_start and seq_a[a_end - 1] == seq_b[b_end - 1]:
        a_end -= 1
        b_end -= 1
    return a_start, a_end, b_start, b_end


def _lcs_ops(seq_a: List[str], seq_b: List[str]) -> List[Op]:
    """두 줄 목록의 LCS 기반 비교 연산 목록을 만든다(가운데 구간 전용)."""
    n = len(seq_a)
    m = len(seq_b)
    # table[i][j] = seq_a[i:], seq_b[j:]의 LCS 길이
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row = table[i]
        next_row = table[i + 1]
        for j in range(m - 1, -1, -1):
            if seq_a[i] == seq_b[j]:
                row[j] = next_row[j + 1] + 1
            elif next_row[j] >= row[j + 1]:
                row[j] = next_row[j]
            else:
                row[j] = row[j + 1]

    ops: List[Op] = []
    i = 0
    j = 0
    while i < n and j < m:
        if seq_a[i] == seq_b[j]:
            ops.append((" ", seq_a[i]))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            ops.append(("-", seq_a[i]))
            i += 1
        else:
            ops.append(("+", seq_b[j]))
            j += 1
    while i < n:
        ops.append(("-", seq_a[i]))
        i += 1
    while j < m:
        ops.append(("+", seq_b[j]))
        j += 1
    return ops


def diff_lines(seq_a: List[str], seq_b: List[str]) -> Tuple[List[Op], bool]:
    """두 줄 목록을 비교해 (연산 목록, 근사 모드 여부)를 돌려준다."""
    a_start, a_end, b_start, b_end = _trim_common(seq_a, seq_b)
    ops: List[Op] = []
    for index in range(a_start):
        ops.append((" ", seq_a[index]))

    middle_a = seq_a[a_start:a_end]
    middle_b = seq_b[b_start:b_end]
    approx = False
    if len(middle_a) * len(middle_b) > MAX_DP_CELLS:
        # 너무 큰 구간: 공통 부분을 찾지 않고 삭제 후 추가로만 표시한다.
        approx = True
        for line in middle_a:
            ops.append(("-", line))
        for line in middle_b:
            ops.append(("+", line))
    else:
        for op in _lcs_ops(middle_a, middle_b):
            ops.append(op)

    for index in range(a_end, len(seq_a)):
        ops.append((" ", seq_a[index]))
    return ops, approx


def summarize(ops: List[Op]) -> Tuple[int, int, int]:
    """(공통, 삭제, 추가) 줄 수를 센다."""
    common = 0
    removed = 0
    added = 0
    for marker, _ in ops:
        if marker == " ":
            common += 1
        elif marker == "-":
            removed += 1
        else:
            added += 1
    return common, removed, added


def format_diff(name_a: str, name_b: str, ops: List[Op], approx: bool = False) -> str:
    """비교 연산 목록을 사람이 읽는 diff 텍스트로 만든다."""
    lines: List[str] = [f"--- {name_a}", f"+++ {name_b}"]
    for marker, text in ops:
        lines.append(f"{marker} {text}")
    common, removed, added = summarize(ops)
    lines.append("")
    lines.append(f"{common} common, {removed} removed, {added} added")
    if approx:
        lines.append("(참고: 입력이 커서 LCS 대신 삭제/추가 나열로 근사 비교했습니다)")
    return "\n".join(lines)


def diff_files(path_a: str, path_b: str) -> str:
    """두 파일을 읽어 비교 결과 문자열을 돌려준다(없는 파일은 예외)."""
    seq_a = read_text_lines(path_a)
    seq_b = read_text_lines(path_b)
    ops, approx = diff_lines(seq_a, seq_b)
    return format_diff(path_a, path_b, ops, approx)
