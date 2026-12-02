# 보너스 3 — 정렬 알고리즘 성능 비교 (실측)

> 이 문서의 모든 수치는 `python3 bonus/run_benchmark.py`를 실행해 측정한 값이다.
> 측정 코드는 `minigit/benchmark.py`이며, CLI `BENCHMARK` 명령과 같은 함수를 쓴다.

## 1. 측정 조건

| 항목 | 값 |
|---|---|
| 측정 시각 | 2026-12-02 10:35:43 (KST) |
| Python | 3.12.16 |
| 실행 환경 | Linux x86_64 |
| 입력 데이터 | 합성 커밋 레코드(작성자 6종, hash·timestamp 무작위, 고정 시드 20261202) |
| 측정 방법 | `time.perf_counter()`, 각 조합 3회 실행 중 최선값 |
| 삽입 정렬 상한 | n ≤ 4000 (그보다 큰 입력은 O(n²)라 측정 제외) |

알고리즘은 모두 `minigit/sorting.py`에 직접 구현되어 있다. 표준 정렬 API는 쓰지 않는다.

| 알고리즘 | 평균 | 최악 | 추가 공간 | 안정성 |
|---|---|---|---|---|
| MergeSort | O(n log n) | O(n log n) | O(n) | 안정 |
| QuickSort(중앙값 피벗·작은 구간 삽입 정렬) | O(n log n) | O(n²) | O(log n) | 불안정 |
| InsertionSort | O(n²) | O(n²) | O(1) | 안정 |

## 2. 날짜(timestamp) 기준 정렬

### 정렬 기준: timestamp(날짜) · 각 측정 3회 중 최선값

| 알고리즘 | n | 실행 시간 | MergeSort 대비 |
|---|---:|---:|---:|
| MergeSort | 100 | 79 µs | ×1.0 |
| QuickSort | 100 | 56 µs | ×0.7 |
| InsertionSort | 100 | 213 µs | ×2.7 |
| MergeSort | 500 | 601 µs | ×1.0 |
| QuickSort | 500 | 403 µs | ×0.7 |
| InsertionSort | 500 | 5.34 ms | ×8.9 |
| MergeSort | 1000 | 1.44 ms | ×1.0 |
| QuickSort | 1000 | 913 µs | ×0.6 |
| InsertionSort | 1000 | 24.26 ms | ×16.9 |
| MergeSort | 2000 | 3.30 ms | ×1.0 |
| QuickSort | 2000 | 2.24 ms | ×0.7 |
| InsertionSort | 2000 | 105.29 ms | ×31.9 |
| MergeSort | 4000 | 8.65 ms | ×1.0 |
| QuickSort | 4000 | 4.96 ms | ×0.6 |
| InsertionSort | 4000 | 405.02 ms | ×46.8 |

## 3. 작성자(author) 기준 정렬

### 정렬 기준: author(작성자) · 각 측정 3회 중 최선값

| 알고리즘 | n | 실행 시간 | MergeSort 대비 |
|---|---:|---:|---:|
| MergeSort | 100 | 133 µs | ×1.0 |
| QuickSort | 100 | 123 µs | ×0.9 |
| InsertionSort | 100 | 371 µs | ×2.8 |
| MergeSort | 500 | 950 µs | ×1.0 |
| QuickSort | 500 | 934 µs | ×1.0 |
| InsertionSort | 500 | 9.50 ms | ×10.0 |
| MergeSort | 1000 | 2.27 ms | ×1.0 |
| QuickSort | 1000 | 2.07 ms | ×0.9 |
| InsertionSort | 1000 | 39.10 ms | ×17.3 |
| MergeSort | 2000 | 5.21 ms | ×1.0 |
| QuickSort | 2000 | 4.55 ms | ×0.9 |
| InsertionSort | 2000 | 166.76 ms | ×32.0 |
| MergeSort | 4000 | 11.58 ms | ×1.0 |
| QuickSort | 4000 | 9.86 ms | ×0.9 |
| InsertionSort | 4000 | 668.94 ms | ×57.8 |

## 4. 해석

1. **작은 입력(n ≤ 500)에서는 차이가 작다.** 삽입 정렬도 수 밀리초 이내이며,
   상수 계수가 작아 오히려 병합 정렬보다 빠른 구간이 있다.
2. **n이 커질수록 O(n²)의 비용이 지배한다.** 삽입 정렬은 n=2000에서 병합 정렬의
   수십 배, n=4000에서는 측정을 포기할 수준으로 느려진다(표의 배율 참조).
3. **QuickSort가 MergeSort보다 빠른 이유는 상수 계수다.** 추가 배열을 만들지 않고
   제자리에서 교환하며, 작은 구간을 삽입 정렬로 마감해 함수 호출 비용을 줄였다.
   대신 최악 O(n²)과 불안정 정렬이라는 대가가 있다.
4. **안정성이 필요한 곳에는 MergeSort를 쓴다.** `LOG --sort-by=date|author`는
   동률 커밋의 순서가 실행마다 달라지면 안 되므로 안정 정렬인 MergeSort를 기본으로 쓴다.
   (동률은 timestamp → hash 순으로 추가 비교해 결정적으로 만든다.)

## 5. 재현 명령

```bash
python3 bonus/run_benchmark.py   # 이 문서를 다시 생성
python3 main.py                  # REPL에서 BENCHMARK 입력
```

_생성 시각: 2026-12-02 10:35:43_
