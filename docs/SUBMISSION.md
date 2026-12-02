# 제출 확인서 — B5-2 CLI Mini Git

## 1. 제출 정보

| 항목 | 내용 |
|---|---|
| 과제명 | 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 — CLI Mini Git |
| 미션 코드 | B5-2 (분야 AI/SW 기초 · 구분 자료구조와 알고리즘 · 필수) |
| 제출자 | 우광택 (@yerihanview) |
| 저장소 | https://github.com/yerihanview/B5-2 |
| 브랜치 | `main` |
| 제출일 | 2026-12-02 |
| 실행 환경 | Python 3.12.16 / 표준 라이브러리만 사용 |

---

## 2. 제출 서약

본 제출물에 대해 아래 사항을 서약합니다.

1. **직접 구현**: 커밋 그래프(DAG), 위상 정렬, 무방향 BFS 최단 경로, 조상 탐색, 역색인,
   정렬 3종(Merge/Quick/Insertion), LCS 줄 비교를 외부 라이브러리 없이 직접 구현했습니다.
2. **표준 정렬 API 미사용**: `sorted()`, `list.sort()`, `heapq.nsmallest` 등 표준 정렬 API를 한 건도
   호출하지 않았습니다. `test/verify_b5_2.py`가 `ast` 모듈로 전체 소스(테스트 제외)를 정적 분석해
   0건임을 강제합니다.
3. **그래프 전용 라이브러리 미사용**: `networkx`, `igraph`, `graphlib` 등을 쓰지 않았습니다.
4. **API 키 미포함**: 저장소의 어떤 파일에도 API 키를 평문으로 남기지 않았습니다.
   파이프라인은 환경변수 `CODY_API_KEY`만 읽고, 실행 로그에는 모델·토큰·지연만 기록합니다.
5. **범위 준수**: 파일 내용 추적, 네트워크 통신, 데이터 영속성은 구현하지 않았습니다(메모리 동작).
6. **수치의 정직성**: 문서에 적은 hash·실행 시간·채점 점수는 모두 실제 실행 결과입니다.
   실행하지 않은 값을 꾸며 적지 않았습니다.

---

## 3. 산출물 링크

| 구분 | 경로 | 설명 |
|---|---|---|
| 진입점 | [`main.py`](../main.py) | `python3 main.py`로 REPL 실행 |
| 커밋 노드 | [`minigit/commit.py`](../minigit/commit.py) | hash·message·author·timestamp·parents |
| 저장소 | [`minigit/repository.py`](../minigit/repository.py) | 브랜치·HEAD·커밋·merge·검색 |
| 정렬 | [`minigit/sorting.py`](../minigit/sorting.py) | MergeSort(안정)·QuickSort·InsertionSort |
| 역색인 | [`minigit/index.py`](../minigit/index.py) | keyword/author 색인 |
| 그래프 | [`minigit/graph.py`](../minigit/graph.py) | 위상 정렬·BFS 최단 경로·조상 |
| 파일 비교 | [`minigit/diff.py`](../minigit/diff.py) | LCS 기반 diff(보너스 1) |
| 벤치마크 | [`minigit/benchmark.py`](../minigit/benchmark.py) | 정렬 성능 실측(보너스 3) |
| CLI | [`minigit/cli.py`](../minigit/cli.py) | 명령 파싱·출력·오류 |
| 검증기 | [`test/verify_b5_2.py`](../test/verify_b5_2.py) | AST 정적 분석 + 100점 채점 |
| 시연 | [`demo.sh`](../demo.sh) | 5단계 원샷 시연 |
| 문서 | [`README.md`](../README.md), [`docs/RTM.md`](RTM.md), [`docs/DEMO_SCENARIO.md`](DEMO_SCENARIO.md), [`docs/AUDIT_REPORT.md`](AUDIT_REPORT.md), [`docs/bonus/SORT_BENCHMARK.md`](bonus/SORT_BENCHMARK.md) | 개요·추적·시연·심사·실측 |

---

## 4. 재현 명령 (검증 3줄)

```bash
python3 main.py                    # REPL 실행 (HELP 로 명령 목록)
python3 test/verify_b5_2.py        # 100/100 ALL PASS, exit 0
bash demo.sh --non-interactive     # 5단계 시연 + 자체 채점, exit 0
```

---

## 5. 제출 시점 검증 결과

| 항목 | 결과 |
|---|---|
| `python3 test/verify_b5_2.py` | **100/100 ALL PASS** (9블록) |
| `bash demo.sh --non-interactive` | **exit 0** (5단계 + 자체 채점) |
| 금지 API 정적 분석 | `sorted()` 0건 · `.sort()` 0건 · 그래프 라이브러리 0건 |
| API 키 평문 검사 | `grep -rnE "sk-cody-live-[0-9A-Za-z]" .` → 0건 |
| 이종 모델 교차 심사 | **96/100, 기능 결함 0건** (3라운드, `gpt-5.4` 별칭 요청) — [`docs/AUDIT_REPORT.md`](AUDIT_REPORT.md) |
