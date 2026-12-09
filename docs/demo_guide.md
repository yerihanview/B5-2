# Mini Git 시연 학습 가이드

[인터랙티브 학습 사이트 (Pages 활성화 후)](https://yerihanview.github.io/B5-2/) · [GitHub 저장소](https://github.com/yerihanview/B5-2)

`demo.sh`의 5개 Step, 21개 명령을 하나의 Repository에서 연속 실행한다. 해시는 실제 SHA-1 생성 규칙으로 재계산한 값이다. 출력은 코드 기반 예상값이며 LOG는 날짜를 생략한 해시 순서 요약이다. 웹 시각화는 Python을 직접 실행하지 않는 학습용 시뮬레이션이다. DAG 화살표는 자식→부모, HEAD·브랜치 화살표는 참조를 나타낸다. 초록색은 추가되거나 탐색한 데이터, 파란색은 참조, 회색은 기존 데이터다.

실행: `bash demo.sh` (Enter로 진행). `main.py`와 달리 `demo.sh`는 `split_command()`와 `execute()`를 직접 호출한다.


## Step 1/5 — DAG 생성

### 1-1. 저장소 초기화

```text
INIT "Alice"
```

Repository.init(): 빈 커밋 저장소와 역색인, main: None, current_branch: main, user: Alice를 설정한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | — | Alice |
| 현재 브랜치 | — | main |
| main | — | — |
| feature | — | — |
| 커밋 수 / 순번 | 0 | 0 |
| 부모 간선 수 | 0 | 0 |
| 키워드/작성자 수 | 0 / 0 | 0 / 0 |

**실행 전 DAG**

```mermaid
flowchart TD
 E[초기화 전 저장소]
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> EMPTY
EMPTY["커밋 없음"]
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="1-1"></div>

**예상 결과**

```text
Initialized repository.
Current branch: main
Current user: Alice
```

### 1-2. 최초 커밋

```text
COMMIT "Initial commit"
```

부모 없는 불변 Commit 생성 → commits에 등록 → main 참조 이동 → initial, commit, alice 색인 등록.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | — | 47b5033a |
| feature | — | — |
| 커밋 수 / 순번 | 0 | 1 |
| 부모 간선 수 | 0 | 0 |
| 키워드/작성자 수 | 0 / 0 | 2 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> EMPTY
EMPTY["커밋 없음"]
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C0
C0["47b5033a · Initial commit · Alice"]
style C0 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| initial | — | 47b5033a |
| commit | — | 47b5033a |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| alice | — | 47b5033a |

<div class="demo-slot" data-step="1-2"></div>

**예상 결과**

```text
[main 47b5033a] Initial commit
```

### 1-3. 브랜치 생성

```text
BRANCH feature
```

현재 HEAD 해시를 branches['feature']에 복사한다. 커밋이나 간선은 추가되지 않는다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | 47b5033a | 47b5033a |
| feature | — | 47b5033a |
| 커밋 수 / 순번 | 1 | 1 |
| 부모 간선 수 | 0 | 0 |
| 키워드/작성자 수 | 2 / 1 | 2 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C0
C0["47b5033a · Initial commit · Alice"]
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C0
feature --> C0
C0["47b5033a · Initial commit · Alice"]
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="1-3"></div>

**예상 결과**

```text
Created branch: feature
```

### 1-4. main 확장

```text
COMMIT "Add main dashboard"
```

최초 커밋을 부모로 새 커밋을 생성한다. main만 이동하고 feature는 최초 커밋에 남는다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | 47b5033a | 5f5b9840 |
| feature | 47b5033a | 47b5033a |
| 커밋 수 / 순번 | 1 | 2 |
| 부모 간선 수 | 0 | 1 |
| 키워드/작성자 수 | 2 / 1 | 5 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C0
feature --> C0
C0["47b5033a · Initial commit · Alice"]
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C1
feature --> C0
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
style C1 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| add | — | 5f5b9840 |
| main | — | 5f5b9840 |
| dashboard | — | 5f5b9840 |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| alice | 47b5033a | 47b5033a, 5f5b9840 |

<div class="demo-slot" data-step="1-4"></div>

**예상 결과**

```text
[main 5f5b9840] Add main dashboard
```

### 1-5. 브랜치 전환

```text
SWITCH feature
```

current_branch만 변경한다. HEAD는 feature가 가리키는 최초 커밋으로 해석된다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | feature |
| main | 5f5b9840 | 5f5b9840 |
| feature | 47b5033a | 47b5033a |
| 커밋 수 / 순번 | 2 | 2 |
| 부모 간선 수 | 1 | 1 |
| 키워드/작성자 수 | 5 / 1 | 5 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C1
feature --> C0
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> feature
main --> C1
feature --> C0
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="1-5"></div>

**예상 결과**

```text
Switched to branch: feature
```

### 1-6. feature 확장

```text
COMMIT "Add login feature"
```

최초 커밋을 부모로 Login 커밋을 생성한다. add 키에는 기존 목록에 새 해시가 추가된다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | feature | feature |
| main | 5f5b9840 | 5f5b9840 |
| feature | 47b5033a | 073ebba9 |
| 커밋 수 / 순번 | 2 | 3 |
| 부모 간선 수 | 1 | 2 |
| 키워드/작성자 수 | 5 / 1 | 7 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> feature
main --> C1
feature --> C0
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> feature
main --> C1
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
style C2 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| add | 5f5b9840 | 5f5b9840, 073ebba9 |
| login | — | 073ebba9 |
| feature | — | 073ebba9 |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| alice | 47b5033a, 5f5b9840 | 47b5033a, 5f5b9840, 073ebba9 |

<div class="demo-slot" data-step="1-6"></div>

**예상 결과**

```text
[feature 073ebba9] Add login feature
```

### 1-7. main 복귀

```text
SWITCH main
```

current_branch만 main으로 바뀐다. HEAD는 Dashboard를 가리킨다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | feature | main |
| main | 5f5b9840 | 5f5b9840 |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 3 | 3 |
| 부모 간선 수 | 2 | 2 |
| 키워드/작성자 수 | 7 / 1 | 7 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> feature
main --> C1
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C1
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="1-7"></div>

**예상 결과**

```text
Switched to branch: main
```

### 1-8. 병합 커밋

```text
MERGE feature
```

main과 feature의 현재 커밋을 순서대로 두 부모에 기록하고 main만 이동한다. 파일 병합이 아니라 DAG 병합이다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | 5f5b9840 | 6c144bbc |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 3 | 4 |
| 부모 간선 수 | 2 | 4 |
| 키워드/작성자 수 | 7 / 1 | 10 / 1 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C1
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C3
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
style C3 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| main | 5f5b9840 | 5f5b9840, 6c144bbc |
| feature | 073ebba9 | 073ebba9, 6c144bbc |
| merge | — | 6c144bbc |
| branch | — | 6c144bbc |
| into | — | 6c144bbc |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| alice | 47b5033a, 5f5b9840, 073ebba9 | 47b5033a, 5f5b9840, 073ebba9, 6c144bbc |

<div class="demo-slot" data-step="1-8"></div>

**예상 결과**

```text
[main 6c144bbc] Merge branch 'feature' into main
Parents: 5f5b9840, 073ebba9
```


## Step 2/5 — 정렬

### 2-1. 위상 정렬

```text
LOG
```

Kahn 알고리즘과 직접 구현한 최소 힙을 사용한다. 남은 부모 수가 0인 노드를 (timestamp, hash) 우선순위로 꺼내고 자식의 남은 부모 수를 감소시킨다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | 6c144bbc | 6c144bbc |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 4 | 4 |
| 부모 간선 수 | 4 | 4 |
| 키워드/작성자 수 | 10 / 1 | 10 / 1 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C3
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 초기 | remaining_parents=[0,1,1,2]; ready=[Initial] |
| Initial pop | ready=[Dashboard, Login]; remaining=[0,0,0,2] |
| Dashboard pop | ready=[Login]; Merge 남은 부모=1 |
| Login pop | ready=[Merge]; Merge 남은 부모=0 |
| Merge pop | ready=[]; order 완성 |

<div class="demo-slot" data-step="2-1"></div>

**예상 결과 (해시 순서 요약)**

```text
47b5033a → 5f5b9840 → 073ebba9 → 6c144bbc
```

### 2-2. 날짜 병합 정렬

```text
LOG --sort-by=date
```

위상 정렬 결과의 복사본을 재귀 분할하고 날짜 → 해시 기준으로 안정 병합한다. DAG와 색인은 불변이다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Alice |
| 현재 브랜치 | main | main |
| main | 6c144bbc | 6c144bbc |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 4 | 4 |
| 부모 간선 수 | 4 | 4 |
| 키워드/작성자 수 | 10 / 1 | 10 / 1 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C3
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 입력 | 위상 순서 복사 |
| 분할 | [Initial, Dashboard] / [Login, Merge] |
| 왼쪽 병합 | Initial → Dashboard |
| 오른쪽 병합 | Login → Merge |
| 최종 병합 | 날짜 기준 원래 순서 유지 |

<div class="demo-slot" data-step="2-2"></div>

**예상 결과 (해시 순서 요약)**

```text
47b5033a → 5f5b9840 → 073ebba9 → 6c144bbc
```


## Step 3/5 — 기존 DAG 확장

### 3-1. 작성자 변경

```text
SETUSER "Zoe"
```

user만 변경한다. 기존 Commit의 author와 작성자 색인은 불변이다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Alice | Zoe |
| 현재 브랜치 | main | main |
| main | 6c144bbc | 6c144bbc |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 4 | 4 |
| 부모 간선 수 | 4 | 4 |
| 키워드/작성자 수 | 10 / 1 | 10 / 1 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C3
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="3-1"></div>

**예상 결과**

```text
Current user: Zoe
```

### 3-2. Zoe 커밋

```text
COMMIT "Write design doc"
```

Merge를 부모로 새 커밋을 추가한다. write, design, doc 및 zoe 색인을 등록한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Zoe | Zoe |
| 현재 브랜치 | main | main |
| main | 6c144bbc | bc3c8c8d |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 4 | 5 |
| 부모 간선 수 | 4 | 5 |
| 키워드/작성자 수 | 10 / 1 | 13 / 2 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C3
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C4
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
style C4 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| write | — | bc3c8c8d |
| design | — | bc3c8c8d |
| doc | — | bc3c8c8d |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| zoe | — | bc3c8c8d |

<div class="demo-slot" data-step="3-2"></div>

**예상 결과**

```text
[main bc3c8c8d] Write design doc
```

### 3-3. 작성자 변경

```text
SETUSER "Bob"
```

user만 Bob으로 바뀐다. 아직 bob 색인 항목은 없다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Zoe | Bob |
| 현재 브랜치 | main | main |
| main | bc3c8c8d | bc3c8c8d |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 5 | 5 |
| 부모 간선 수 | 5 | 5 |
| 키워드/작성자 수 | 13 / 2 | 13 / 2 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C4
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
```

역색인은 변경되지 않는다.

<div class="demo-slot" data-step="3-3"></div>

**예상 결과**

```text
Current user: Bob
```

### 3-4. Bob 커밋

```text
COMMIT "Fix payment bug"
```

Zoe 커밋을 부모로 새 커밋을 추가한다. fix, payment, bug 및 bob 색인을 등록한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | bc3c8c8d | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 5 | 6 |
| 부모 간선 수 | 5 | 6 |
| 키워드/작성자 수 | 13 / 2 | 16 / 3 |

**실행 전 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C4
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
```

**실행 후 DAG**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
style C5 fill:#dcfce7,stroke:#16a34a,color:#14532d
```

**키워드 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| fix | — | 0eec0f7e |
| payment | — | 0eec0f7e |
| bug | — | 0eec0f7e |

**작성자 역색인 변경**

| 키 | 이전 | 이후 |
|---|---|---|
| bob | — | 0eec0f7e |

<div class="demo-slot" data-step="3-4"></div>

**예상 결과**

```text
[main 0eec0f7e] Fix payment bug
```

### 3-5. 작성자 병합 정렬

```text
LOG --sort-by=author
```

작성자 소문자 → timestamp → hash 순으로 비교한다. Alice 네 개, Bob, Zoe 순으로 출력된다. 부모보다 자식이 먼저 출력될 수 있지만 DAG는 변경되지 않는다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 입력 | Alice, Alice, Alice, Alice, Zoe, Bob |
| 분할 | [Initial, Dashboard, Login] / [Merge, Design, Payment] |
| 왼쪽 정렬 | Initial → Dashboard → Login |
| 오른쪽 하위 병합 | Merge → Design (Alice &lt; Zoe) |
| 오른쪽 병합 | Merge → Payment → Design (Bob &lt; Zoe) |
| 최종 병합 | Alice × 4 → Bob → Zoe |

<div class="demo-slot" data-step="3-5"></div>

**예상 결과 (해시 순서 요약)**

```text
47b5033a → 5f5b9840 → 073ebba9 → 6c144bbc → 0eec0f7e → bc3c8c8d
```


## Step 4/5 — 그래프 탐색

### 4-1. 무방향 최단 경로

```text
PATH 5f5b9840 073ebba9
```

부모+자식으로 BFS 층을 만든다. 두 최단 경로의 길이는 2이며 Initial 경유가 문자열 사전순으로 앞선다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 거리 0 | 5f5b9840 |
| 거리 1 | 47b5033a, 6c144bbc |
| 거리 2 | 073ebba9, bc3c8c8d |
| 동률 비교 | 5f5b9840->47b5033a->073ebba9 vs 5f5b9840->6c144bbc->073ebba9 |
| 경로 복원 | 5f5b9840->47b5033a->073ebba9 |

<div class="demo-slot" data-step="4-1"></div>

**예상 결과**

```text
Path: 5f5b9840->47b5033a->073ebba9
```

### 4-2. 무방향 최단 경로

```text
PATH 47b5033a 6c144bbc
```

거리 1의 Dashboard/Login을 발견한다. 거리 2에서 Merge를 발견하고 Login 경유를 사전순 최소 경로로 선택한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 거리 0 | 47b5033a |
| 거리 1 | 5f5b9840, 073ebba9 |
| 거리 2 | 6c144bbc |
| 동률 비교 | 47b5033a->5f5b9840->6c144bbc vs 47b5033a->073ebba9->6c144bbc |
| 경로 복원 | 47b5033a->073ebba9->6c144bbc |

<div class="demo-slot" data-step="4-2"></div>

**예상 결과**

```text
Path: 47b5033a->073ebba9->6c144bbc
```

### 4-3. 모든 조상

```text
ANCESTORS 6c144bbc
```

부모 방향 DFS를 수행하며 stack과 found로 중복을 방지한다. 전체 위상 순서에서 found에 속한 노드만 추출한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 초기 | stack=[6c144bbc]; found=[] |
| Merge pop | stack=[5f5b9840, 073ebba9]; found=[5f5b9840, 073ebba9] |
| Login pop | stack=[5f5b9840, 47b5033a]; found=[5f5b9840, 073ebba9, 47b5033a] |
| Initial pop | stack=[5f5b9840]; found 불변 |
| Dashboard pop | stack=[]; Initial 중복 제외 |
| 위상 순서 | 47b5033a → 5f5b9840 → 073ebba9 |

<div class="demo-slot" data-step="4-3"></div>

**예상 결과**

```text
Ancestors of 6c144bbc: 3 commit(s)
- 47b5033a: Initial commit
- 5f5b9840: Add main dashboard
- 073ebba9: Add login feature
```


## Step 5/5 — 역색인 검색

### 5-1. 키워드 검색

```text
SEARCH "login"
```

tokenize → keyword_index[login] → commits[hash]. 전체 커밋을 순회하지 않는다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 토큰화 | ["login"] |
| 색인 조회 | login → 073ebba9 |
| 커밋 조회 | 073ebba9 → Add login feature |

<div class="demo-slot" data-step="5-1"></div>

**예상 결과**

```text
Found 1 commit(s) for "login":
- 073ebba9: Add login feature
```

### 5-2. 작성자 검색

```text
SEARCH --author=Bob
```

normalize_text → author_index[bob] → commits[hash]. 작성자 이름 전체를 대소문자 무시하여 조회한다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 정규화 | Bob → bob |
| 색인 조회 | bob → 0eec0f7e |
| 커밋 조회 | 0eec0f7e → Fix payment bug |

<div class="demo-slot" data-step="5-2"></div>

**예상 결과**

```text
Found 1 commit(s) authored by Bob:
- 0eec0f7e: Fix payment bug
```

### 5-3. 복수 키워드 검색

```text
SEARCH "payment bug"
```

tokenize → 두 색인 목록 조회 → _intersect(left, right) → commits[hash]. AND 조건이며 연속 구절 검색은 아니다.

| 상태 | 실행 전 | 실행 후 |
|---|---|---|
| 작성자 | Bob | Bob |
| 현재 브랜치 | main | main |
| main | 0eec0f7e | 0eec0f7e |
| feature | 073ebba9 | 073ebba9 |
| 커밋 수 / 순번 | 6 | 6 |
| 부모 간선 수 | 6 | 6 |
| 키워드/작성자 수 | 16 / 3 | 16 / 3 |

**DAG — 변경 없음**

```mermaid
flowchart TD
HEAD --> main
main --> C5
feature --> C2
C0["47b5033a · Initial commit · Alice"]
C1["5f5b9840 · Add main dashboard · Alice"]
C1 --> C0
C2["073ebba9 · Add login feature · Alice"]
C2 --> C0
C3["6c144bbc · Merge branch 'feature' into main · Alice"]
C3 --> C1
C3 --> C2
C4["bc3c8c8d · Write design doc · Zoe"]
C4 --> C3
C5["0eec0f7e · Fix payment bug · Bob"]
C5 --> C4
```

역색인은 변경되지 않는다.

| 알고리즘 단계 | 내부 상태 |
|---|---|
| 토큰화 | ["payment", "bug"] |
| 색인 조회 | payment → 0eec0f7e; bug → 0eec0f7e |
| 교집합 | 0eec0f7e |
| 커밋 조회 | 0eec0f7e → Fix payment bug |

<div class="demo-slot" data-step="5-3"></div>

**예상 결과**

```text
Found 1 commit(s) for "payment bug":
- 0eec0f7e: Fix payment bug
```

## 전체 역색인

| 키워드 | 해시 목록 |
|---|---|
| initial | 47b5033a |
| commit | 47b5033a |
| add | 5f5b9840, 073ebba9 |
| main | 5f5b9840, 6c144bbc |
| dashboard | 5f5b9840 |
| login | 073ebba9 |
| feature | 073ebba9, 6c144bbc |
| merge | 6c144bbc |
| branch | 6c144bbc |
| into | 6c144bbc |
| write | bc3c8c8d |
| design | bc3c8c8d |
| doc | bc3c8c8d |
| fix | 0eec0f7e |
| payment | 0eec0f7e |
| bug | 0eec0f7e |

| 작성자 | 해시 목록 |
|---|---|
| alice | 47b5033a, 5f5b9840, 073ebba9, 6c144bbc |
| zoe | bc3c8c8d |
| bob | 0eec0f7e |

## 소스

[repository.py](https://github.com/yerihanview/B5-2/blob/main/minigit/repository.py) · [graph.py](https://github.com/yerihanview/B5-2/blob/main/minigit/graph.py) · [sorting.py](https://github.com/yerihanview/B5-2/blob/main/minigit/sorting.py) · [index.py](https://github.com/yerihanview/B5-2/blob/main/minigit/index.py) · [cli.py](https://github.com/yerihanview/B5-2/blob/main/minigit/cli.py)
