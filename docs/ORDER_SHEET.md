# B5-2 Lean MBO Order Sheet (내부 작업 지시서) v1.0

> **수석 아키텍트**: 우광택 (@yerihanview)
> **발행 주체**: 오케스트레이터 에이전트 토토 (Pickle)
> **수행 에이전트**: 코디세이 Public API (`claude-sonnet-4`) — 무인(Headless) 초안 생성
> **과제명**: 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 — CLI Mini Git (B5-2)
> **적용 방법론**: 린 에이전틱 개발 방법론 META_GUIDE v3.5 (ADR-004, ADR-008, ADR-014, ADR-015, ADR-016, ADR-018)
> **발행일**: 2026-12-02

> 이 문서는 **평가 대상 산출물이 아닌 내부 작업 계약서(RFC)**다 (ADR-018 원칙 1).
> 평가자는 `README.md`, `docs/`, `main.py`와 실제 실행 결과만 본다.

---

## 1. Objective (북극성)

Git의 커밋 구조(DAG), 위상 정렬, 무방향 최단 경로, 역색인을 표준 정렬 API 없이 직접 구현한
CLI 기반 Mini Git을 납품한다. 평가자는 별도 설치 없이 `python3 main.py`로 REPL을 열고
`INIT`→`COMMIT`→`BRANCH`→`MERGE`→`LOG`/`PATH`/`ANCESTORS`/`SEARCH`를 순서대로 입력해
동작을 확인할 수 있어야 하며, `python3 test/verify_b5_2.py` 한 줄로 100점 만점 기계 채점과
`bash demo.sh` 한 줄로 원샷 시연이 재현되어야 한다.

---

## 2. Definition of Done (DoD 9대)

### [DoD-1] 진입점·실행
- 루트 `main.py`: `python main.py` / `python3 main.py` 즉시 실행. `PYTHONPATH` 설정 불필요.
- Python 3.10+ 표준 라이브러리만 사용. 그래프 전용 라이브러리(`networkx`, `igraph`, `graphlib` 등) 금지.
- `README.md` 1개 + 모듈 분리 시 루트 기준 import 가능 구조.

### [DoD-2] CLI 공통 규칙
- 명령어 대소문자 무시(`INIT`/`init`). `shlex` 기반 따옴표 파싱, 닫히지 않은 따옴표는 `Invalid args`.
- 옵션 표기 `SEARCH --author=<name>`, `LOG --sort-by=date|author`.
- 표준 오류: `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`,
  `Unknown command: <cmd>`, `Not initialized. Run INIT <user_name>`, `Branch already exists: <name>`,
  `No commits yet`, `No such file: <path>`, `Cannot merge a branch into itself: <name>`.
- `exit`/`quit`/EOF 종료 코드 0.

### [DoD-3] 커밋 그래프
- 커밋 필드 `hash`, `message`, `author`, `timestamp`, `parents`(0개 이상).
- DAG 유지(부모는 항상 자식보다 먼저 생성). hash는 세션 내 유일, hashmap(dict) O(1) 조회.
- 해시는 (순번, 작성자, 메시지, 부모) 기반 SHA-1 앞 8자리 — 같은 명령 열이면 같은 hash(재현 가능).

### [DoD-4] 정렬 직접 구현
- `sorted()`, `list.sort()` 호출 0건(AST 정적 분석으로 강제). `heapq.nsmallest`도 금지.
- 안정 병합 정렬(MergeSort) + QuickSort + InsertionSort 직접 구현, 비교 함수 주입으로 정렬 기준 전환.
- `LOG --sort-by=date`: timestamp 오름차순, 동률은 hash. `--sort-by=author`: author(대소문자 무시) → timestamp → hash.

### [DoD-5] 역색인
- `keyword -> commit_hash 목록`, `author -> commit_hash 목록` 2종.
- 메시지 `split()` + 소문자 정규화 토큰(양끝 문장부호 제거), 작성자 대소문자 무시.
- `SEARCH <keyword>`(여러 단어는 AND), `SEARCH --author=<name>`.

### [DoD-6] 명령 세트
- `INIT <user_name>`, `BRANCH <branch_name>`, `SWITCH <branch_name>`, `COMMIT <message>`,
  `MERGE <branch_name>`(2-부모 merge commit), `LOG [--sort-by=...]`, `PATH <c1> <c2>`,
  `ANCESTORS <commit_hash>`, `SEARCH ...`, `DIFF <file1> <file2>`, `BENCHMARK`, `STATUS`, `SETUSER`, `HELP`.
- `LOG`는 부모가 자식보다 먼저(위상 정렬), hash/author/timestamp/message 식별 가능.
- `PATH`는 무방향 간선 BFS 최단 경로, 경로 없으면 `No path`, 동일 길이 다수면 경로 문자열 사전순 최소.
- `ANCESTORS`는 도달 가능한 모든 조상(자기 자신 제외).

### [DoD-7] 보너스 3종
- `DIFF`: 줄 단위 LCS 직접 구현, 공통/삭제/추가 구분 + 요약.
- `MERGE`: 현재 HEAD와 대상 HEAD를 부모로 하는 merge commit, LOG/PATH/ANCESTORS 연동.
- `BENCHMARK`: Merge/Quick/Insertion 3종, 입력 크기별 실측, `docs/bonus/SORT_BENCHMARK.md`에 수치 기록.

### [DoD-8] 검증·시연
- `test/verify_b5_2.py`: AST 정적 분석(금지 API 0건) + 9블록 100점 기능 채점, 100/100 ALL PASS 시 종료 코드 0.
- `demo.sh`: 5단계 원샷 시연(+ `--non-interactive`), 임시 파일 자동 정리, 종료 코드 0.

### [DoD-9] 거버넌스·이력
- `docs/ORDER_SHEET.md`, `docs/RTM.md`, `docs/SUBMISSION.md`, `docs/PROJECT_MANIFEST.json`,
  `docs/DEMO_SCENARIO.md`, `docs/AUDIT_REPORT.md`, `docs/bonus/SORT_BENCHMARK.md`.
- `pipeline/generate.py` 실행 로그(`pipeline/runs/*.json`, 키 제외), Conventional Commits, `yerihanview/B5-2` main 푸시.

---

## 3. 절대 준수 규칙

1. API 키(`sk-cody-live-...`) 평문을 저장소에 커밋되는 어떤 파일에도 남기지 않는다. 푸시 전 `grep -rnE "sk-cody-live-[0-9A-Za-z]" .` 0건.
2. 표준 정렬 API와 그래프 라이브러리 금지. 위반은 미션 실격 사유다.
3. 파일 내용 추적·네트워크 통신·데이터 영속성은 구현하지 않는다(메모리 동작).
4. 문서의 수치는 실제 실행 결과와 일치해야 한다. 실행하지 않은 값을 꾸며 적지 않는다.
5. 주요 함수·클래스에 docstring과 한국어 주석을 남긴다.

---

## 4. 산출물 목록

| 구분 | 경로 | 설명 |
|---|---|---|
| 진입점 | `main.py` | REPL 실행 |
| 패키지 | `minigit/commit.py` | 커밋 노드 |
| 패키지 | `minigit/sorting.py` | Merge/Quick/Insertion 정렬 |
| 패키지 | `minigit/index.py` | 역색인 |
| 패키지 | `minigit/graph.py` | 위상 정렬·BFS 최단 경로·조상 |
| 패키지 | `minigit/diff.py` | LCS 줄 비교 |
| 패키지 | `minigit/repository.py` | 저장소 상태·브랜치·머지 |
| 패키지 | `minigit/benchmark.py` | 정렬 성능 실측 |
| 패키지 | `minigit/cli.py` | 명령 해석·출력 |
| 검증 | `test/verify_b5_2.py` | 100점 무인 채점기 |
| 시연 | `demo.sh` | 5단계 시연 러너 |
| 파이프라인 | `pipeline/generate.py` | 무인 초안 생성(키는 환경변수) |
| 문서 | `docs/*` | 지시서·RTM·제출서·매니페스트·시연·감사·보너스 |

---

## 5. 검증 계획

1. 로컬: `python3 test/verify_b5_2.py` → 100/100 ALL PASS.
2. 시연: `bash demo.sh --non-interactive` → exit 0.
3. 이종 모델 적대적 교차 심사: `gpt-5.4`(생성에 미사용)에 미션 원문+전체 코드만 제공하고
   자체 채점기 결과를 배제한 채 항목별 PASS/FAIL·100점 점수를 받아 `docs/AUDIT_REPORT.md`에 수록.
4. Fresh clone: `/tmp/b5-2-fresh-verify`에서 2·3 재실행.
