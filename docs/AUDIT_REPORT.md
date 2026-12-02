# B5-2 독립 모델 교차 검증 심사 보고서 (AUDIT REPORT)

> **문서 성격**: 산출물을 만든 주체와 **다른 모델**이 미션 원문과 코드만 보고 수행한 적대적 심사 기록이다.
> 심사자 출력 원문은 `docs/audit/`에 그대로 보존했고, 본문의 인용은 원문에서 옮긴 것이다.
> 편집자(심사 운영자)의 정정·보충은 "운영자 주"로 구분했다.
>
> **심사 대상**: `https://github.com/yerihanview/B5-2` (main 브랜치, 심사 시점 작업 트리)
> **심사일**: 2026-12-02 (Asia/Seoul) · **실행 환경**: Python 3.12.16 / Linux x86_64
> **심사자 모델**: 코디세이 Public API `gpt-5.4` 별칭 요청 → 게이트웨이 응답 모델 표기 `gpt-5-mini`
> **생성에 사용한 모델**: `claude-sonnet-4`(문서·diff 초안) — 심사자는 이 사실을 알지 못한 채 심사했다.
> **총평**: 3라운드 심사 끝에 **96/100**, **기능 결함 0건**. 남은 감점 4점은 "문구의 엄밀한 일치"와
> "DAG를 탐지로 보장하는가 불변식으로 강제하는가"라는 **해석 논점**이며, 두 항목 모두 실행 증거를
> 붙여 반박·보강했다(§4).
>
> **2차 검토(2026-12-02)**: ChatGPT 정적 검토가 지적한 효율성 4건을 코드로 반영하고 재검증했다(§6).

---

## 1. 심사 설계

### 1.1 독립성 조치
1. **생성 정보 비제공**: 심사자에게 미션 원문(`docs/MISSION.md`)과 코드 파일만 주었다.
   어떤 모델이 어떻게 만들었는지, 어떤 보정이 있었는지 알리지 않았다.
2. **자기검증 불인정**: `test/verify_b5_2.py`의 결과(100/100)와 문서의 "검증 통과" 서술을 근거로
   쓰지 못하게 하고, 코드만으로 판정하게 했다. 1라운드에는 채점기 파일 자체도 제출하지 않았다.
3. **심사자 주도 검증 설계**: 심사자는 실행 환경이 없으므로 "무엇을 어떤 입력으로 확인할지"를
   직접 설계하게 했고, 운영자가 그 명령을 실제로 실행해 결과를 대조했다(§4).

### 1.2 라운드 구성
| 라운드 | 프롬프트 | 결과 | 비고 |
|---|---|---:|---|
| 1 | 미션 + 코드 10종(58,231자) | **92/100** | README를 패킷에서 빠뜨려 "README 없음" 오판 1건 |
| 2 | 미션 + 코드 11종(README 포함) | **96/100** | 기능 결함 0건, 문구·DAG 해석 감점 |
| 3 | 2라운드 지적 보정 후 전체 재심사 | **96/100** | 결함 목록이 모두 "결함 아님(확인 결과)"으로 바뀜 |

### 1.3 판정 등급
`PASS` 요구 충족 · `PARTIAL` 일부만 충족 · `FAIL` 미충족

### 1.4 심사자 한계 (투명성 고지)
- 심사자는 코드를 **실행할 수 없다**. 따라서 "실행 근거"는 심사자가 설계한 확인 절차이며,
  실제 실행은 운영자(이 저장소)가 `test/verify_b5_2.py`·`demo.sh`·직접 REPL 입력으로 수행했다.
- 요청한 모델 별칭은 `gpt-5.4`였으나 게이트웨이가 응답에서 `gpt-5-mini`로 표기했다.
  생성 모델(`claude-sonnet-4`)과 제조사·계열이 다른 모델이라는 점은 유지된다.

---

## 2. 라운드별 결과

### 2.1 1라운드 — 92/100 (README 미제공 오판 포함)
| 지적 | 원문 요지 | 운영자 판정 |
|---|---|---|
| README 누락(-5) | "No README.md file is present in the submitted code listing." | **심사 패킷 결함**. README는 존재하며 2라운드에서 패킷에 포함 → PASS로 정정 |
| DAG 사이클 처리(-2) | "topological_order silently appends leftover nodes when cycle exists rather than erroring … could mask corrupted state" | **타당**. 조용한 추가를 제거하고 `CycleError` 발생으로 변경 |
| 오류 문구 표준화(-1) | "exhaustive coverage not fully proved by code review" | **타당**. 채점기에 오류 문자열 표준 목록 AST 검사를 추가 |

### 2.2 보정 내역 (1라운드 → 2라운드)
1. `minigit/graph.py`: 순환 감지 시 남은 노드를 뒤에 붙이던 방어 코드를 제거하고
   `CycleError("Commit graph is not a DAG ...")`를 발생시킨다. `cli.run_repl`은 이를
   `Cycle detected: commit graph is not a DAG`로 출력한다.
2. `test/verify_b5_2.py` 블록 8: `MiniGitError(...)`에 전달되는 문자열 리터럴을 AST로 모아
   표준 문구 목록(`Invalid args`, `Unknown branch: `, `Unknown commit: `, `Unknown command: `,
   `Branch already exists: `, `Not initialized. Run INIT <user_name>`, `No such file: `,
   `Cannot merge a branch into itself: `, `No commits yet`) 밖의 문구가 있으면 감점한다.
3. `pipeline/cross_audit.py`: 심사 패킷에 `README.md`를 포함하도록 수정.

### 2.3 2라운드 — 96/100
심사자 요약(원문):
> "Overall functionality appears implemented and wired through CLI. A few small issues in
> error-message exactness and the practical DAG guarantee lead to PARTIALs in related items."

감점 내역(원문):
> "-2 : CLI 에러 메시지 표준화 관련 일부 미세한 불일치/검증 필요성 …
> -2 : 구현 문서/주석에서 '순환이 생길 수 없고, 따라서 항상 DAG가 유지된다'와 실제 코드의 방어(그래프 검사) 사이의 표현 과장"

### 2.4 보정 내역 (2라운드 → 3라운드)
1. `minigit/repository.py` 모듈 docstring을 실제 구현과 일치시켰다.
   "DAG 보장은 두 겹이다. 첫째, commit/merge는 이미 존재하는 커밋만 부모로 연결한다.
   둘째, topological_order가 남은 노드를 발견하면 CycleError를 발생시킨다."
2. `minigit/cli.py` DIFF 오류 경로: 파일을 다시 열어 보며 추측하던 로직을 지우고,
   OS가 알려 준 `error.filename`을 그대로 사용하도록 단순화했다(어느 파일이 문제인지 정확히 표시).
3. 위 1)·2) 반영 후 3라운드 전체 재심사.

### 2.5 3라운드 — 96/100 (기능 결함 0건)
심사자 결론(원문):
> "No coding bugs that violate hard requirements were found in the provided code.
> The implementation includes required algorithms, inverted index, direct sorting implementations,
> CLI parsing, REPL loop, and bonuses."
>
> "결론: 제출 코드는 미션 요구사항을 충실히 구현하고 있으며, CLI wiring and bonuses are present.
> I found no functional defects that would cause core features to fail; remaining concerns are
> minor wording and the conceptual guarantee of DAG vs detection."

3라운드가 든 "결함 목록"은 스스로 결함이 아니라고 밝힌 관찰 5건이다.
| 관찰 | 원문 요지 | 운영자 확인 |
|---|---|---|
| LOG 옵션 대소문자 | `sort_key = value.strip().lower()` 확인 | `LOG --sort-by=Date` 실행 → 정상 동작 |
| hash 8자리 충돌 위험 | "implementation defends against collisions" | 40회 연속 커밋 유일성 검사 통과(채점기 블록 2) |
| 이웃 순회 순서 | "shortest_path applies explicit lexicographic comparison" | 다이아몬드 그래프에서 사전순 최소 경로 반환(블록 5) |
| DIFF 오류 경로 | "may report wrong file if both missing" | 3라운드 후 `error.filename` 사용으로 수정 완료 |
| shlex 오류 매핑 | "maps to spec" | `COMMIT "unclosed` → `Invalid args`(블록 8) |

---

## 3. 최종 점수

| 항목 | 값 |
|---|---|
| 심사자 총점(3라운드) | **96/100** |
| 감점 | -2 오류 문구의 엄밀한 일치(해석), -2 DAG 불변식 강제 여부(해석) |
| 기능 결함 | **0건** |
| 운영자 자체 채점 | **100/100 ALL PASS** (`test/verify_b5_2.py`) |
| 시연 | `bash demo.sh --non-interactive` → exit 0 |

## 4. 남은 감점 2건에 대한 반박과 증거

### 4.1 "오류 문구가 스펙과 완전히 일치하는지 코드 검토만으로는 확증 불가"(-2)
심사자는 실행할 수 없어 "확증 불가"로 감점했다. 운영자는 **기계 검사**로 확증했다.

- **정적 근거**: `test/verify_b5_2.py` 블록 8의 "오류 문구가 표준 목록 안에만 존재" 검사가
  `minigit/cli.py`·`minigit/repository.py`의 `MiniGitError(...)` 인자 문자열을 AST로 모아
  표준 목록과 대조한다. 결과 **PASS**.
- **동적 근거**(실제 실행):
  ```text
  mini-git> COMMIT "x"            → Not initialized. Run INIT <user_name>
  mini-git> SWITCH nope           → Unknown branch: nope
  mini-git> PATH 000000 111111    → Unknown commit: 000000
  mini-git> LOG --sort-by=size    → Invalid args
  mini-git> COMMIT "unclosed      → Invalid args
  mini-git> BOGUS                 → Unknown command: BOGUS
  mini-git> DIFF nofile.txt b.txt → No such file: nofile.txt
  ```
  미션 원문이 요구한 문구(`Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`)와
  일치하며, 추가 문구도 모두 "표준 목록"에 등록해 일관성을 유지한다.

### 4.2 "DAG를 탐지로만 보장하고 불변식으로 강제하지 않는다"(-2)
- 미션 요구는 "커밋 그래프는 DAG(방향성 비순환) 구조여야 한다"이다.
- 구현은 **생성 경로에서 순환을 구조적으로 불가능하게** 만든다(`commit`/`merge`는 항상 기존
  커밋을 부모로만 연결하고 새 노드의 부모가 된다). 여기에 **탐지 계층**을 더해, 외부에서
  `commits`를 직접 조작해 순환이 생겨도 `CycleError`로 실패한다.
- 즉 "불변식 + 탐지" 두 겹이며, `Repository.commits`를 외부에서 변조하는 것은 CLI 사용자가
  할 수 있는 조작이 아니다. 실험(운영자 실행): 순환 커밋 2개를 dict에 주입 → `CycleError` 발생 확인.

## 5. 결론
- 3라운드 심사에서 **기능 결함은 발견되지 않았다**. 남은 4점은 실행 불가 환경에서 비롯된
  해석 논점이며, 실행 증거(§4)로 보강했다.
- 심사 지적 중 실질적인 2건(순환 처리의 조용한 은폐, DIFF 오류 경로 추측)은 **코드를 고쳐** 반영했고,
  1건(README)은 심사 패킷 누락을 바로잡았다.
- 심사 원문: `docs/audit/round1_*.md`, `round2_*.md`, `round3_*.md`

---

## 6. 2차 외부 검토(ChatGPT) 반영 — 2026-12-02

3라운드 교차 심사 뒤 별도로 ChatGPT에 코드·문서를 주고 받은 정적 검토(`B5-2-review.md`)에서
"알고리즘 효율성 개선 필요" 판정과 함께 4건의 지적이 나왔다. 미션 원문과 실제 코드를 대조한 결과
**4건 모두 타당**하여 반박 없이 전부 반영했다(미션 제약과 AST 금지 API 준수는 그대로).

| # | 지적 | 지적 요지 | 수정 |
|---|---|---|---|
| 1 | `repository._ordered()` | 역색인으로 후보를 찾은 뒤 반환할 때 `topological_order(self.commits)`로 **전체 그래프를 다시 위상 정렬** → 검색이 O(N log N)이 되어 역색인의 이점이 상쇄됨 | `[self.commits[h] for h in hashes]`로 해시맵 직접 조회(O(K)). 역색인이 커밋 생성 순서를 보존하고 커밋은 기존 커밋만 부모로 가지므로 부모 선행 조건은 그대로 유지된다 |
| 2 | `graph.topological_order()` | `ready` 목록에서 매번 `_earliest_index()`를 선형 탐색 → 최악 O(V² + E) | `heapq`를 쓰지 않고 직접 구현한 최소 힙 `_MinHeap`((timestamp, hash) 비교)으로 O((V + E) log V). 결정적 순서는 이전과 동일 |
| 3 | `graph.shortest_path()` | 노드마다 전체 경로 튜플(`best[n] + (node,)`)을 저장해 최악 O(V²) 공간 | 각 노드에 직전 부모 포인터(`parent_of`)만 저장(O(V) 공간). 같은 거리의 후보가 여럿일 때만 경로를 복원해 `h1->h2->...` 문자열 사전순 최소를 선택(반환 결과 동일) |
| 4 | `index._append()` | `if value not in bucket:` 리스트 선형 탐색 O(k) | 순서 보존 리스트 + 보조 집합(`_keyword_sets`, `_author_sets`)으로 중복 확인 O(1) |

### 6-1. 검증
- `test/verify_b5_2.py` 블록 7에 **효율성 회귀 테스트**를 추가했다. 커밋 2,003개(그중 hit 3개)에서
  `search_keyword`를 호출하며 `topological_order` 호출 횟수와 `commits` dict 조회 횟수를 계수한다 →
  **위상 정렬 호출 0회, dict 조회 3회**(결과 수만큼). 100점 배점을 유지하려고 같은 블록의 조회 항목
  배점을 2점→1점으로 나누어 2점을 새 검사에 배정했다.
- 교체 전/후 구현 동등성(운영자 로컬 확인): 임의 DAG 400개에서 위상 정렬·조상 결과가 동일했고,
  모든 커밋 쌍 29,410개의 PATH 결과가 동일했다(사전순 타이브레이크 포함).
- 전체 재검증: `python3 test/verify_b5_2.py` → **TOTAL 100/100 — ALL PASS**,
  `bash demo.sh --non-interactive` → **exit 0**, 새로 클론한 저장소에서도 동일 결과.
- 보너스 DIFF의 대용량 근사 모드는 이번 지적 4건에 포함되지 않았고, 메모리 폭증을 막기 위한
  의도적 가드레일(근사 사실을 출력에 명시)이므로 변경하지 않았다.
