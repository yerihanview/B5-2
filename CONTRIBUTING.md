# B5-2 저장소 운영 및 기여 가이드 (Contributing Guide)

본 저장소는 **린 에이전틱 개발 방법론(Lean Agentic Methodology)**에 기반해 운영됩니다.
수석 아키텍트의 수동 감시 없이도 산출물의 무결성을 공학적으로 보증하는 것이 목표이며,
아래 규칙은 "말"이 아니라 "실행되는 검사"로 강제됩니다.

---

## 1. 디렉토리 구조 및 역할 분담 (SSOT)

저장소 루트에는 진입점과 운영 문서만 두고, 구현·검증·문서를 분리합니다.

* **루트 (`/`)**
  - `main.py`: REPL 진입점. 실행에 필요한 패키지 경로를 스스로 보정한다.
  - `README.md`: 개요·산출물·설계 결정·실행 방법·요구 충족 매트릭스.
  - `CONTRIBUTING.md`: 저장소 운영 및 검증 규칙(본 문서).
  - `demo.sh`: 평가자용 5단계 시연 러너(대화형/비대화형).
  - `.gitignore`: `__pycache__`, 초안(`pipeline/drafts`), 실행 로그 배제.
* **`minigit/` (핵심 구현)**
  - `commit.py` 커밋 노드, `repository.py` 저장소·브랜치·HEAD, `sorting.py` 정렬 3종,
    `index.py` 역색인, `graph.py` 위상 정렬·최단 경로·조상, `diff.py` LCS 비교,
    `benchmark.py` 성능 실측, `cli.py` 명령 해석.
  - 알고리즘 로직은 명령 해석(`cli.py`)과 분리되어 있어 단위 검증이 가능하다.
* **`test/` (검증)**
  - `verify_b5_2.py`: AST 정적 분석 + 9블록 100점 무인 채점기.
  - `INTERNAL_TEST_REPORT.md`: 채점 결과, 파이프라인 초안 결함과 보정 기록.
* **`pipeline/` (무인 생성)**
  - `generate.py`: 코디세이 API로 초안 생성(키는 환경변수만, 초안은 `drafts/`에만).
  - `build_manifest.py`: 산출물 해시·검증 이력을 `docs/PROJECT_MANIFEST.json`으로 갱신.
  - `runs/*.json`: 호출 메타데이터(모델·토큰·지연). 키는 기록하지 않는다.
* **`docs/` (설계·거버넌스)**
  - `MISSION.md`(원문), `ORDER_SHEET.md`(내부 계약), `RTM.md`(추적 매트릭스),
    `SUBMISSION.md`(제출 서약), `PROJECT_MANIFEST.json`, `DEMO_SCENARIO.md`,
    `AUDIT_REPORT.md`, `bonus/SORT_BENCHMARK.md`.

---

## 2. 코드 변경 규칙

1. **금지 API는 예외 없다.**
   `sorted()`, `list.sort()`, `heapq.nsmallest`, 그래프 전용 라이브러리(`networkx`·`igraph`·`graphlib`)를
   쓰지 않는다. 정렬이 필요하면 `minigit/sorting.py`의 함수에 비교 함수를 넘긴다.
   ```python
   from minigit.sorting import merge_sort, compare_by_date
   ordered = merge_sort(commits, compare_by_date)   # sorted(commits, key=...) 금지
   ```
2. **알고리즘은 `cli.py`에 두지 않는다.** 탐색·정렬·인덱싱은 각 모듈의 함수/클래스로 분리한다.
3. **오류 문구는 표준 목록만 쓴다.** 새 문구가 필요하면 `cli.py` 상단 docstring의 목록과
   `docs/RTM.md`를 함께 갱신한다.
4. **hash 재료를 바꾸지 않는다.** `(순번, 작성자, 메시지, 부모)` 조합은 재현 가능한 시연·검증의
   전제다. 바꾸면 `demo.sh`, 문서 예시, `test/verify_b5_2.py` 기대값을 함께 갱신한다.

---

## 3. 변경 시 필수 검증 (Definition of Done)

```bash
python3 test/verify_b5_2.py          # 1) 100/100 ALL PASS (exit 0)
bash demo.sh --non-interactive       # 2) 시연 전체 exit 0
grep -rnE "sk-cody-live-[0-9A-Za-z]" .        # 3) API 키 평문 0건
```

1. **기능 변경**: 위 1)·2)를 모두 통과해야 한다. 채점기 블록이 요구를 직접 관측하므로,
   채점기를 고쳐서 통과시키는 변경은 금지한다(요구가 바뀐 경우에만 RTM과 함께 수정).
2. **문서 수치 변경**: `docs/bonus/SORT_BENCHMARK.md`는 손으로 고치지 않고
   `python3 bonus/run_benchmark.py`로 다시 생성한다.
3. **커밋 규칙**: Conventional Commits(`feat:`, `fix:`, `docs:`, `test:`, `chore:`) 단위로 나누고,
   커밋 메시지에 검증 결과(예: `test: 100/100 ALL PASS`)를 남긴다.

---

## 4. 보안 규칙

- 코디세이 API 키는 **환경변수 `CODY_API_KEY`로만** 전달한다. 코드·문서·로그·JSON 어디에도 평문을 남기지 않는다.
- 푸시 전 `grep -rn "sk-cody-live" .` 결과가 0건인지 확인한다.
- 초안(`pipeline/drafts/`)과 실행 로그(`demo_run.log`)는 커밋하지 않는다.
