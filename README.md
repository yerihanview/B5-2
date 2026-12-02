# B5-2 · CLI Mini Git — 커밋 그래프로 버전 이력을 기록하는 작은 프로그램

> Git의 커밋 구조(DAG)를 직접 구현한 CLI 기반 Mini Git입니다. 위상 정렬 로그, 무방향 최단 경로,
> 역색인 검색, 안정 정렬 직접 구현, 그리고 보너스 3종(diff·merge·정렬 성능 비교)을 포함합니다.
> 표준 정렬 API(`sorted()`, `list.sort()`)와 그래프 전용 라이브러리는 사용하지 않았습니다.

---

## 1. 미션 정보

### 1-1. 미션 요약
- **분야**: AI/SW 기초 · **구분**: 자료구조와 알고리즘 · **학습시간**: 80시간 · **필수/선택**: 필수
- **과제명**: 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 (B5-2)
- **주요 내용**: 커밋 노드(`hash`, `message`, `author`, `timestamp`, `parents`)로 DAG를 만들고,
  브랜치 생성·전환, 머지 커밋, 위상 정렬 로그, 두 커밋 사이 최단 경로, 조상 탐색,
  역색인 기반 검색을 `mini-git>` REPL에서 수행합니다.

### 1-2. 미션의 학습 목표
1. **커밋 그래프**: 부모(0개 이상)만 가진 노드로 DAG를 만들고, 순환이 생기지 않는 이유를 설명할 수 있다.
2. **위상 정렬**: "부모가 항상 자식보다 먼저" 출력되도록 Kahn 알고리즘 성격의 순서를 구현한다.
3. **최단 경로**: 커밋-부모 연결을 무방향 간선으로 볼 때 BFS로 간선 수 최소 경로를 찾고,
   동일 길이가 여러 개면 경로 문자열 사전순 최소를 고른다.
4. **조상 탐색**: 한 커밋에서 부모 방향으로 도달 가능한 모든 커밋을 빠짐없이 찾는다.
5. **정렬 직접 구현**: 병합·퀵·삽입 정렬을 직접 쓰고, 비교 함수 교체로 정렬 기준을 바꾼다.
6. **역색인**: `keyword → commit_hash`, `author → commit_hash` 색인으로 전체 순회 없이 후보를 찾고,
   시간복잡도 관점에서 순회 검색보다 빠른 이유를 설명한다.

### 1-3. 개발 환경 및 제약사항
- **언어/런타임**: Python 3.10+ (검증 환경 Python 3.12.16), 표준 라이브러리만 사용
- **실행**: `python main.py` / `python3 main.py` (별도 설치·`PYTHONPATH` 설정 불필요)
- **금지**: `sorted()`, `list.sort()`, `heapq.nsmallest` 등 표준 정렬 API 전부, 그래프 전용 라이브러리
  (`networkx`, `igraph`, `graphlib`, ...). `test/verify_b5_2.py`가 AST로 0건을 강제한다.
- **범위 제외**: 파일 내용 추적, 네트워크 통신, 데이터 영속성(메모리 동작으로 충분)

---

## 2. 수행 결과

### 2-1. 산출물 목록
| 구분 | 파일 경로 | 설명 |
|---|---|---|
| **진입점** | [`main.py`](main.py) | REPL 실행 엔트리 포인트 |
| **커밋 노드** | [`minigit/commit.py`](minigit/commit.py) | `hash`·`message`·`author`·`timestamp`·`parents` 불변 노드 |
| **저장소** | [`minigit/repository.py`](minigit/repository.py) | 커밋 저장소(dict), 브랜치·HEAD, merge, 검색, 상태 |
| **정렬** | [`minigit/sorting.py`](minigit/sorting.py) | MergeSort(안정)·QuickSort·InsertionSort 직접 구현 |
| **역색인** | [`minigit/index.py`](minigit/index.py) | keyword/author → commit hash 색인 |
| **그래프** | [`minigit/graph.py`](minigit/graph.py) | 위상 정렬, 무방향 BFS 최단 경로, 조상 탐색 |
| **파일 비교** | [`minigit/diff.py`](minigit/diff.py) | LCS 기반 줄 단위 diff (보너스 1) |
| **벤치마크** | [`minigit/benchmark.py`](minigit/benchmark.py) | 정렬 3종 입력 크기별 실측 (보너스 3) |
| **CLI** | [`minigit/cli.py`](minigit/cli.py) | `shlex` 파싱, 명령 디스패치, 표준 오류 문구 |
| **검증기** | [`test/verify_b5_2.py`](test/verify_b5_2.py) | AST 정적 분석 + 9블록 100점 무인 채점 |
| **시연 러너** | [`demo.sh`](demo.sh) | 5단계 원샷 시연 (`--non-interactive` 지원) |
| **보너스 실측** | [`docs/bonus/SORT_BENCHMARK.md`](docs/bonus/SORT_BENCHMARK.md) | 정렬 3종 실측 수치와 해석 |
| **문서** | [`docs/`](docs/) | 지시서·RTM·제출서·매니페스트·시연 시나리오·감사 보고서 |

### 2-2. 리포지토리 폴더 구조
```text
B5-2/
├── main.py                        # 진입점 (python3 main.py)
├── README.md                      # 본 문서
├── CONTRIBUTING.md                # 저장소 운영·검증 규칙
├── demo.sh                        # 5단계 시연 러너
├── minigit/                       # 🌿 구현 패키지
│   ├── commit.py                  # 커밋 노드
│   ├── repository.py              # 저장소·브랜치·HEAD·merge
│   ├── sorting.py                 # Merge / Quick / Insertion 정렬
│   ├── index.py                   # 역색인
│   ├── graph.py                   # 위상 정렬 · BFS 최단 경로 · 조상
│   ├── diff.py                    # LCS 줄 비교
│   ├── benchmark.py               # 정렬 성능 실측
│   └── cli.py                     # REPL 명령 해석
├── test/
│   ├── verify_b5_2.py             # 100점 무인 채점기
│   └── INTERNAL_TEST_REPORT.md    # 내부 검증·파이프라인 결함 기록
├── pipeline/
│   ├── generate.py                # 무인 초안 생성(키는 환경변수)
│   └── runs/*.json                # 호출 메타데이터(키 제외)
├── bonus/
│   └── run_benchmark.py           # 실측 문서 생성 러너
└── docs/
    ├── MISSION.md                 # 미션 원문(텍스트)
    ├── ORDER_SHEET.md             # 내부 작업 지시서 (DoD 9대)
    ├── RTM.md                     # 요구사항 추적 매트릭스
    ├── SUBMISSION.md              # 제출 서약·산출물 링크
    ├── PROJECT_MANIFEST.json      # 프로젝트 이력·산출물 해시
    ├── DEMO_SCENARIO.md           # 자동/수동 시연 절차
    ├── AUDIT_REPORT.md            # 이종 모델 적대적 교차 심사 결과
    └── bonus/SORT_BENCHMARK.md    # 보너스 3 실측 수치
```

### 2-3. 명령 요약
| 명령 | 동작 |
|---|---|
| `INIT <user_name>` | 저장소 초기화, `main` 브랜치 생성, HEAD·작성자 설정 |
| `BRANCH <branch_name>` | 현재 HEAD를 가리키는 브랜치 생성 |
| `SWITCH <branch_name>` | HEAD를 해당 브랜치로 이동 |
| `COMMIT <message>` | 현재 HEAD를 부모로 커밋 생성 + 역색인 갱신 |
| `MERGE <branch_name>` | 현재 HEAD와 대상 HEAD를 부모로 하는 2-부모 merge commit 생성 |
| `LOG [--sort-by=date\|author]` | 기본은 위상 정렬(부모 먼저), 옵션은 직접 구현 정렬 |
| `PATH <commit1> <commit2>` | 무방향 최단 경로, 없으면 `No path` |
| `ANCESTORS <commit_hash>` | 도달 가능한 모든 조상(자기 자신 제외) |
| `SEARCH <keyword>` · `SEARCH --author=<name>` | 역색인 검색(여러 단어는 AND) |
| `DIFF <file1> <file2>` | 줄 단위 LCS 비교(공통/삭제/추가) |
| `BENCHMARK` | 정렬 3종 입력 크기별 실측표 |
| `STATUS` · `SETUSER <name>` · `HELP` · `EXIT`/`QUIT` | 상태 요약·작성자 변경·도움말·종료 |

---

## 3. 개발 과정에서 추가로 결정한 사항

1. **커밋 hash를 재현 가능하게 만들었다.**
   해시 재료는 `(순번, 작성자, 메시지, 부모 hash)`이며 생성 시각을 넣지 않습니다.
   세션 내 유일성은 순번이 보장하고, 같은 명령 열을 다시 실행하면 같은 hash가 나옵니다.
   덕분에 `demo.sh`가 해시를 고정해 시연할 수 있고, 검증기·문서·감사 보고서가 같은 값을 공유합니다.

2. **LOG 기본 순서는 Kahn 위상 정렬 + "가장 이른 커밋 우선" 선택.**
   준비된 커밋 중 `(timestamp, hash)`가 가장 작은 것을 고르므로, 같은 그래프에는 항상 같은 순서가
   나옵니다(결정적). 동시에 부모가 자식보다 먼저 출력되는 조건을 구조적으로 만족합니다.
   준비 집합은 직접 구현한 최소 힙(`graph._MinHeap`)에 담아 꺼내므로 O((V + E) log V)입니다(2차 검토 반영).

3. **PATH 타이브레이크는 튜플이 아니라 실제 문자열 비교로 구현했다.**
   요구사항이 "`hash1->hash2->...` 문자열의 사전순"으로 정의되어 있어, 경로를 문자열로 만든 뒤
   비교합니다. BFS로 층별 최단 거리를 구한 다음, 층 순서대로 각 노드의 사전순 최소 경로를 확정합니다.
   각 노드에는 전체 경로가 아니라 직전 노드 포인터만 저장하고(공간 O(V)), 같은 거리의 후보가
   여럿일 때만 경로 문자열을 복원해 비교합니다(2차 검토 반영).

4. **MERGE는 fast-forward 없이 항상 2-부모 커밋을 만든다.**
   이미 조상인 브랜치를 병합해도 merge commit을 생성합니다. 요구사항이 "부모가 2개인 merge commit"을
   명시하고, LOG·PATH·ANCESTORS 연동을 검증하려면 그래프에 실제 노드가 있어야 하기 때문입니다.

5. **역색인 토큰은 소문자 정규화에 양끝 문장부호 제거를 더했다.**
   요구 최소 기준은 `split()` + `lower()`이지만, `"Add login, feature"`처럼 쉼표가 붙은 토큰 때문에
   `SEARCH login`이 실패하지 않도록 양끝 문장부호를 떼어 냅니다(내부 하이픈은 유지).
   작성자 색인은 대소문자를 무시합니다.

6. **`SETUSER`를 확장 명령으로 두었다.**
   미션은 `INIT`만 작성자를 정합니다. 다중 작성자에서 `LOG --sort-by=author`과 `SEARCH --author`가
   의미를 가지려면 작성자를 바꿀 수 있어야 하므로, 저장소를 유지한 채 작성자만 바꾸는 명령을 더했습니다.

7. **diff는 `difflib` 없이 LCS DP로 구현하고, 큰 입력은 근사 모드로 전환한다.**
   공통 접두·접미를 먼저 잘라내고 가운데 구간에만 DP를 적용합니다. 셀 수가 400만을 넘으면
   삭제/추가 나열로 근사하고 그 사실을 출력에 명시합니다(조용히 틀린 결과를 내지 않는다).

8. **`test/verify_b5_2.py`는 자기 주장을 믿지 않는다.**
   소스코드를 AST로 정적 분석해 금지 API 0건을 확인하고, 기능은 `subprocess`로 CLI를 직접 실행하거나
   모듈을 import해 관측한 값만으로 채점합니다. 최단 경로·조상은 채점기 안에 독립 구현을 두고 대조합니다.

9. **2차 외부 검토(ChatGPT)의 효율성 지적 4건을 코드로 반영했다.**
   검색은 역색인 결과 hash를 해시맵에서 직접 조회하고(검색마다 전체 그래프를 위상 정렬하던 경로 제거),
   위상 정렬은 직접 구현한 최소 힙을 쓰며, PATH는 직전 노드 포인터만 저장하고, 역색인 등록은
   보조 집합으로 중복을 확인합니다. 내역과 검증은 `docs/AUDIT_REPORT.md` §6에 있다.

### 3-1. 한계 (Limitations)
1. **파일 내용을 추적하지 않는다.** 미션 범위에 따라 커밋은 메타데이터만 담습니다.
   따라서 `merge`는 파일 충돌 해결이 아니라 그래프상의 병합 노드 생성입니다.
2. **영속성이 없다.** 프로세스가 끝나면 저장소가 사라집니다(메모리 동작).
3. **hash는 8자리 축약형**이라 이론상 충돌 여지가 있습니다. 충돌 시 nonce를 올려 재생성하지만,
   실제 Git처럼 전체 SHA-1을 쓰지는 않습니다.
4. **PATH는 무방향 그래프 기준**이므로 실제 Git의 방향성(조상 관계)과 다릅니다. 미션 정의를 따른 결과입니다.

---

## 4. 미션 목표 충족 매트릭스
| 미션 요구 | 세부 요구 | 구현 | 검증 증거 |
|---|---|---|---|
| 커밋 자료구조 | `hash`·`message`·`author`·`timestamp`·`parents`, 0개 이상 부모 | `minigit/commit.py`, `repository.py` | `verify_b5_2.py` 블록 2 |
| DAG·유일 hash | 순환 없음, 세션 내 hash 중복 금지, hashmap 조회 | `repository.py` | 블록 2(40회 연속 커밋 유일성) |
| CLI 공통 규칙 | 대소문자 무시, 따옴표 인자, 옵션 표기, 표준 오류 | `cli.py`(`shlex`) | 블록 8 |
| LOG 위상 정렬 | 부모가 항상 자식보다 먼저 | `graph.topological_order` | 블록 3 |
| LOG 정렬 옵션 | `--sort-by=date\|author` | `sorting.compare_by_date/author` | 블록 4 |
| PATH | 무방향 BFS 최단, `No path`, 사전순 타이브레이크 | `graph.shortest_path` | 블록 5 |
| ANCESTORS | 도달 가능한 모든 조상 | `graph.ancestors` | 블록 6 |
| 역색인 | keyword·author 2종, 소문자 정규화, 검색 O(결과 수) | `index.py`, `repository.py` | 블록 7 |
| 정렬 직접 구현 | `sorted()`/`list.sort()` 금지, 기준 전환 | `sorting.py` | 블록 1(AST), 4(안정성) |
| 보너스 1 | `diff <file1> <file2>` 추가/삭제/공통 | `diff.py` | 블록 9 |
| 보너스 2 | `merge <branch>` 2-부모 커밋, 그래프 연동 | `repository.merge` | 블록 2·9 |
| 보너스 3 | 정렬 2종 이상 입력 크기별 실측 + 수치 기록 | `benchmark.py`, `docs/bonus/` | 블록 9, 실측 문서 |

---

## 5. 실행 방법

### 5-1. REPL 실행
```bash
python3 main.py
```
```text
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice
mini-git> commit "Initial commit"
[main 47b5033a] Initial commit
mini-git> branch feature
Created branch: feature
mini-git> switch feature
Switched to branch: feature
mini-git> commit "Add login feature"
[feature 8a8a0e2b] Add login feature
mini-git> switch main
Switched to branch: main
mini-git> log
commit 47b5033a (Alice, 2026-12-02 10:36:05) [main]
    Initial commit
commit 8a8a0e2b (Alice, 2026-12-02 10:36:05) [feature]
    Add login feature
    parents: 47b5033a
```
> 위 hash는 같은 명령 열을 실행하면 항상 같은 값이 나옵니다(재현 가능한 hash 설계).

### 5-2. 원샷 시연
```bash
bash demo.sh                     # 엔터를 누르며 5단계 진행
bash demo.sh --non-interactive   # 무인 실행(CI·검증용)
```

### 5-3. 자체 검증(100점 무인 채점)
```bash
python3 test/verify_b5_2.py
# TOTAL 100/100 — ALL PASS
```

### 5-4. 보너스 실측 문서 재생성
```bash
python3 bonus/run_benchmark.py   # docs/bonus/SORT_BENCHMARK.md 갱신
```

---

## 6. 외부 문서 링크
- **요구사항 추적**: [`docs/RTM.md`](docs/RTM.md) — 미션 요구 ↔ 구현 ↔ 검증 1:1 대응
- **시연 절차**: [`docs/DEMO_SCENARIO.md`](docs/DEMO_SCENARIO.md) — 자동·수동 시연 가이드
- **교차 심사**: [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) — 이종 모델(gpt-5.4) 적대적 심사 기록
- **보너스 실측**: [`docs/bonus/SORT_BENCHMARK.md`](docs/bonus/SORT_BENCHMARK.md)
- **내부 검증 기록**: [`test/INTERNAL_TEST_REPORT.md`](test/INTERNAL_TEST_REPORT.md) — 채점 결과·파이프라인 결함 보정
