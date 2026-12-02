# B5-2 시연 검증 시나리오 (Demo Scenario)

본 문서는 CLI Mini Git의 핵심 기능을 단계별로 시연하고 검증하는 절차를 정리한다.
자동 실행(`demo.sh`)과 터미널 직접 입력(수동) 두 가지를 제공한다.

---

## 0. 준비

- Python 3.10+ 만 있으면 된다(외부 패키지 설치 없음).
- 모든 명령은 저장소 루트에서 실행한다.

```bash
cd B5-2
python3 --version        # 3.10 이상
```

시나리오는 아래 다이아몬드 그래프를 만든다. 이 구조가 `PATH` 타이브레이크와 `ANCESTORS`를
한 번에 보여 주기 때문에 시연의 기준 그래프로 쓴다.

```text
        c0  Initial commit
       /  \
   c1 main  c2 feature        (c1: Add main dashboard, c2: Add login feature)
       \  /
        c3  Merge branch 'feature' into main
```
- `c1 → c3 → c2` 와 `c1 → c0 → c2` 는 **둘 다 2간선**이다.
  → `PATH c1 c2`는 경로 문자열 사전순으로 더 작은 쪽을 골라야 한다.

---

## 1. 자동 시연 (demo.sh)

```bash
bash demo.sh                     # 엔터를 누르며 5단계 진행
bash demo.sh --non-interactive   # 무인 실행 (CI·자동 검증)
```

| 단계 | 내용 | 확인 포인트 |
|---|---|---|
| Step 1 | `INIT`·`COMMIT`·`BRANCH`·`SWITCH`·`MERGE` | 브랜치별 커밋 배치, merge commit의 부모 2개 |
| Step 2 | `LOG`, `LOG --sort-by=date` | 부모가 자식보다 먼저 출력되는가 |
| Step 3 | `SETUSER` 후 `LOG --sort-by=author` | 작성자 이름 오름차순인가 |
| Step 4 | `PATH`, `ANCESTORS` | 최단 경로 선택과 조상 전수 |
| Step 5 | `SEARCH`·`DIFF`·`BENCHMARK` | 역색인 결과, diff 마커, 정렬 실측표 |
| 마지막 | `test/verify_b5_2.py` | 100/100 ALL PASS, 종료 코드 0 |

종료 코드 확인:
```bash
bash demo.sh --non-interactive; echo "exit=$?"   # exit=0
```

---

## 2. 수동 시연 (터미널 직접 입력)

`python3 main.py` 를 실행한 뒤 아래를 순서대로 입력한다. 프롬프트는 `mini-git>` 이다.

### Step 1 — 기본 명령 (저장소·브랜치·커밋)

```text
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit "Initial commit"
[main 47b5033a] Initial commit

mini-git> branch feature
Created branch: feature

mini-git> commit "Add main dashboard"
[main 5f5b9840] Add main dashboard

mini-git> switch feature
Switched to branch: feature

mini-git> commit "Add login feature"
[feature 073ebba9] Add login feature

mini-git> switch main
Switched to branch: main

mini-git> merge feature
[main 6c144bbc] Merge branch 'feature' into main
Parents: 5f5b9840, 073ebba9
```
**검증 포인트**
- `branch feature`는 그 시점 HEAD(`47b5033a`)를 가리키고, 이후 `feature`의 커밋은 `c0`을 부모로 한다.
- `merge`는 fast-forward 없이 **부모가 2개**인 커밋을 만든다.
- 위 hash는 같은 명령 열이면 항상 같다(재현 가능한 hash 설계: 순번·작성자·메시지·부모 기반).

### Step 2 — LOG (위상 정렬)

```text
mini-git> log
commit 47b5033a (Alice, <시각>) 
    Initial commit
commit 5f5b9840 (Alice, <시각>)
    Add main dashboard
    parents: 47b5033a
commit 073ebba9 (Alice, <시각>) [feature]
    Add login feature
    parents: 47b5033a
commit 6c144bbc (Alice, <시각>) [main]
    Merge branch 'feature' into main
    parents: 5f5b9840, 073ebba9
```
**검증 포인트**: 어떤 줄에서도 `parents:`에 적힌 hash가 그 커밋보다 위에 있다(부모 선행).
최신순 정렬이 아니라 **위상 정렬**이라는 점이 핵심이다.

### Step 3 — LOG 정렬 옵션 (직접 구현 정렬)

```text
mini-git> log --sort-by=date
# timestamp 오름차순. 동률이면 hash 순.

mini-git> init "Zoe"
mini-git> commit "Write design doc"
mini-git> setuser "Alice"
mini-git> commit "Add login feature"
mini-git> setuser "Mike"
mini-git> commit "Fix payment bug"
mini-git> log --sort-by=author
# Alice → Mike → Zoe 순(작성자 이름 오름차순)
```
**검증 포인트**: 정렬은 `minigit/sorting.py`의 안정 병합 정렬이 수행한다.
`sorted()`·`list.sort()`는 코드 어디에도 없다.

### Step 4 — PATH · ANCESTORS

```text
mini-git> path 5f5b9840 073ebba9
Path: 5f5b9840->47b5033a->073ebba9

mini-git> path 47b5033a 6c144bbc
Path: 47b5033a->073ebba9->6c144bbc

mini-git> ancestors 6c144bbc
Ancestors of 6c144bbc: 3 commit(s)
- 47b5033a: Initial commit
- 5f5b9840: Add main dashboard
- 073ebba9: Add login feature
```
**검증 포인트**
- `PATH`는 커밋-부모 연결을 **무방향 간선**으로 보고 BFS로 최단(간선 수 최소)을 찾는다.
- 후보가 둘 이상이면 `h1->h2->...` 문자열 사전순 최소를 고른다. 위 첫 예시에서
  `...->6c144bbc->...`(merge 경유)와 `...->47b5033a->...`(root 경유)가 모두 2간선인데,
  두 번째 요소 `47b5033a`가 더 작아 root 경유 경로가 선택된다.
- 두 번째 예시(root → merge)도 `47b5033a->073ebba9->6c144bbc`(2간선)와
  `47b5033a->5f5b9840->6c144bbc`(2간선) 중 사전순 최소를 고른 결과다.
- `ANCESTORS`는 도달 가능한 모든 조상을 빠짐없이, 부모가 먼저 나오는 순서로 출력한다.

### Step 5 — SEARCH (역색인)

```text
mini-git> init "Alice"
mini-git> commit "Add login feature, with tests"
mini-git> setuser "Bob"
mini-git> commit "Fix payment bug"
mini-git> search "login"
Found 1 commit(s) for "login":
- <hash>: Add login feature, with tests

mini-git> search --author=Bob
Found 1 commit(s) authored by Bob:
- <hash>: Fix payment bug

mini-git> search "payment bug"
Found 1 commit(s) for "payment bug":
- <hash>: Fix payment bug
```
**검증 포인트**: 검색은 전체 커밋을 훑지 않고 `keyword → hash`, `author → hash` 색인을 조회한다.
여러 단어는 AND 조건이며, 작성자 검색은 대소문자를 무시한다.

### Step 6 — 보너스: DIFF · BENCHMARK

```text
mini-git> diff before.txt after.txt
--- before.txt
+++ after.txt
  alpha
  beta
- gamma
+ GAMMA
  delta
+ epsilon

3 common, 1 removed, 2 added

mini-git> benchmark
Sorting benchmark (key=timestamp, best of rounds)
Algorithm            n          time    vs MergeSort
----------------------------------------------------
MergeSort          100         90 µs            x1.0
QuickSort          100         64 µs            x0.7
InsertionSort      100        198 µs            x2.2
...
```
**검증 포인트**
- `diff`는 LCS DP로 계산하고 공통(` `)/삭제(`-`)/추가(`+`)를 구분하며 요약 통계를 붙인다.
- `benchmark`는 Merge/Quick/Insertion을 입력 크기별로 실측해 표로 보여 준다.
  수치는 실행 환경에 따라 달라지며, 문서 기록본은 `docs/bonus/SORT_BENCHMARK.md`다.

### Step 7 — 오류 처리 확인

```text
mini-git> switch nope
Unknown branch: nope

mini-git> path 000000 111111
Unknown commit: 000000

mini-git> commit
Invalid args

mini-git> log --sort-by=size
Invalid args

mini-git> commit "unclosed
Invalid args

mini-git> exit
```
**검증 포인트**: 모든 오류는 표준 문구 목록 안에서만 나오고, REPL은 죽지 않는다.

---

## 3. 자체 채점

```bash
python3 test/verify_b5_2.py
```

| 블록 | 내용 | 배점 |
|---|---|---|
| 1 | 산출물·정적 규칙(AST 금지 API) | 15 |
| 2 | 기본 명령·커밋 구조 | 15 |
| 3 | LOG 위상 정렬 | 10 |
| 4 | LOG 정렬 옵션·안정성 | 10 |
| 5 | PATH 최단 경로·타이브레이크·No path | 15 |
| 6 | ANCESTORS | 10 |
| 7 | 역색인 | 10 |
| 8 | CLI 규칙·오류 | 5 |
| 9 | 보너스 3종 | 10 |
| **합계** | **100/100 ALL PASS 시 exit 0** | **100** |

---

## 4. 문제가 생겼을 때

| 증상 | 확인 |
|---|---|
| `python3: can't open file 'main.py'` | 저장소 루트에서 실행했는지 확인 |
| `Not initialized. Run INIT <user_name>` | 모든 명령 전에 `INIT`을 먼저 실행해야 한다 |
| `No commits yet` | `BRANCH`/`MERGE`는 커밋이 최소 1개 있어야 한다 |
| `No path` | 두 커밋이 그래프에서 연결되어 있는지 `LOG`로 확인 |
| hash가 문서와 다르다 | 명령 열이 달라지면 hash도 달라진다(순번 기반). 시나리오를 그대로 따라 입력 |
