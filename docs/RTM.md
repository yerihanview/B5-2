# RTM — 요구사항 추적성 매트릭스 (B5-2 CLI Mini Git)

> **미션**: 파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 (자료구조와 알고리즘)
> **검증 기준**: `python3 test/verify_b5_2.py` → 100/100 ALL PASS (2026-12-02 실측)
> **방법론**: 린 에이전틱 META_GUIDE v3.5 · ADR-008(교차 감사) · ADR-015(보너스 필수화) · ADR-018(산출물 주도 설계)
> **근거 문서**: `docs/MISSION.md`(미션 원문 텍스트), `docs/ORDER_SHEET.md`(DoD 9대)

상태 표기: ✅ 검증 통과 · 📄 문서 산출물 · 🔁 자동 생성

---

## 1. 필수 요구사항 (미션 §2·§4)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법(채점기 블록) | 상태 |
|---|---|---|---|---|
| R-01 | 진입점 `main.py` 1개 + `README.md` 1개, `python main.py` 즉시 실행 (§2-5) | `main.py`, `README.md` | 블록 1 — 필수 산출물·즉시 실행 | ✅ |
| R-02 | Python 3.10+ 표준 라이브러리만 사용, 그래프 전용 라이브러리 금지 (§7) | `minigit/*` | 블록 1 — AST import 검사 | ✅ |
| R-03 | `main.py`에서 `PYTHONPATH` 없이 패키지 import | `main.py`(`sys.path` 보정) | 블록 1 — `subprocess` 실행 | ✅ |
| R-04 | 명령어 대소문자 무시 (§4-1) | `cli.execute`(`command.upper()`) | 블록 8 — `init`/`CoMmIt` | ✅ |
| R-05 | 공백 포함 인자 따옴표 파싱, 예외 시 `Invalid args` (§4-1) | `cli.split_command`(`shlex`) | 블록 8 — 따옴표/미닫힘 | ✅ |
| R-06 | 옵션 표기 `SEARCH --author=`, `LOG --sort-by=` (§4-1) | `cli._option_value` | 블록 4·7 | ✅ |
| R-07 | 표준 오류 문구 `Invalid args`, `Unknown branch:`, `Unknown commit:` 등 (§4-1) | `cli`, `repository.MiniGitError` | 블록 8 | ✅ |
| R-08 | `exit`/`quit` 종료 (§2-4) | `cli.run_repl` | 블록 8 — exit/quit/EOF | ✅ |
| R-09 | 커밋 노드 5필드, 부모 0개 이상 (§4-2) | `minigit/commit.py` | 블록 2 — 5필드·부모 구성 | ✅ |
| R-10 | DAG 유지(순환 없음) (§4-2) | `repository.commit/merge`(부모=기존 HEAD) | 블록 2 — 부모 체인 무결 | ✅ |
| R-11 | 커밋 저장소 hashmap 조회 (§4-2) | `Repository.commits: dict`, `resolve` | 블록 2 — dict 조회 | ✅ |
| R-12 | 세션 내 hash 유일 (§4-2) | `Repository._make_hash`(순번+nonce) | 블록 2 — 40회 연속 커밋 | ✅ |
| R-13 | 역색인 keyword→hash, author→hash 2종 (§4-3) | `minigit/index.py` | 블록 7 — 두 색인 조회 | ✅ |
| R-14 | 메시지 `split()` + `lower()` 정규화 (§4-3) | `index.tokenize` | 블록 7 — 토큰 검증 | ✅ |
| R-15 | `sorted()`/`list.sort()` 금지 (§4-4, §7) | `minigit/sorting.py` | 블록 1 — AST 0건 | ✅ |
| R-16 | 비교 기준 전환(date/author) (§4-4) | `sorting.compare_by_date/author` | 블록 4 — 두 기준 정렬 | ✅ |
| R-17 | `INIT <user>`: 초기화, main 브랜치, HEAD, author (§4-5) | `Repository.init` | 블록 2·8 | ✅ |
| R-18 | `BRANCH <name>`: HEAD를 가리키는 브랜치 생성 (§4-5) | `Repository.create_branch` | 블록 2 — 브랜치 배치 | ✅ |
| R-19 | `SWITCH <name>`: HEAD 이동, 없는 브랜치는 오류 (§4-5) | `Repository.switch` | 블록 2·8 | ✅ |
| R-20 | `COMMIT <msg>`: HEAD를 부모로 생성 + 색인 갱신 (§4-5) | `Repository.commit` | 블록 2·7 | ✅ |
| R-21 | `LOG`: 부모가 자식보다 먼저(위상 정렬) (§4-5) | `graph.topological_order` | 블록 3 — 부모 선행 | ✅ |
| R-22 | `LOG`: hash/author/timestamp/message 식별 가능 (§4-5) | `cli._format_commit` | 블록 3 — 4필드 표기 | ✅ |
| R-23 | `LOG --sort-by=date|author` (§4-5) | `Repository.sorted_log` | 블록 4 — 오름차순 확인 | ✅ |
| R-24 | `PATH`: 무방향 간선 최단 경로, 없으면 `No path` (§4-5) | `graph.shortest_path` | 블록 5 — 독립 BFS 대조 | ✅ |
| R-25 | 최단 경로 다수 시 경로 문자열 사전순 최소 (§4-5) | `graph._path_less`·층별 확정 | 블록 5 — 타이브레이크 | ✅ |
| R-26 | `ANCESTORS`: 도달 가능한 모든 조상 (§4-5) | `graph.ancestors` | 블록 6 — 독립 도달성 대조 | ✅ |
| R-27 | `SEARCH <keyword>` / `--author=<name>` 역색인 기반 (§4-5) | `Repository.search_*` | 블록 7 — CLI 결과 | ✅ |
| R-28 | 주요 함수·클래스 docstring·주석 (§7) | 전 모듈 | 육안 확인(감사 보고서 §2) | ✅ |

## 2. 보너스 요구사항 (미션 §5)

| ID | 요구사항 | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| B-01 | `diff <file1> <file2>` 줄 단위 비교 | `minigit/diff.py`, `cli` DIFF | 블록 9 — 마커·요약 | ✅ |
| B-02 | 추가/삭제/공통 줄 구분 출력 | `diff.format_diff` | 블록 9 — `+`/`-`/공백 | ✅ |
| B-03 | `merge <branch>` 2-부모 merge commit | `Repository.merge` | 블록 2·9 — 부모 2개 | ✅ |
| B-04 | merge 후 LOG/PATH/ANCESTORS 정상 연동 | `graph.*`(그래프 일반 탐색) | 블록 9 — 연결성·조상 포함 | ✅ |
| B-05 | 서로 다른 정렬 알고리즘 2개 이상 구현 | `sorting.merge_sort/quick_sort/insertion_sort` | 블록 4 — 결과 일치 | ✅ |
| B-06 | 입력 크기별 실행 시간 실측 비교 | `benchmark.run_benchmark`, `BENCHMARK` | 블록 9 — 알고리즘 3종·크기 5종 | ✅ |
| B-07 | 실측 수치 문서 기록 | `docs/bonus/SORT_BENCHMARK.md` 🔁 | 블록 1 — 수치 존재 | ✅ |

## 3. 제약·품질 요구 (미션 §7)

| ID | 요구사항 | 구현/검증 | 상태 |
|---|---|---|---|
| Q-01 | 알고리즘 로직을 독립 함수/클래스로 분리 | `sorting`·`graph`·`index`·`diff` 모듈 분리 | ✅ |
| Q-02 | 파일 내용 추적 미구현(메타데이터 중심) | `Commit`은 파일 스냅샷을 갖지 않음 | ✅ |
| Q-03 | 네트워크 통신 미구현 | 런타임 코드에 `urllib`·`socket` 없음(AST 확인) | ✅ |
| Q-04 | 데이터 영속성 미구현(메모리 동작) | `Repository`는 프로세스 메모리 | ✅ |
| Q-05 | 데이터 구조는 기본 자료형만 | `list`/`dict`/`set`/`tuple` | ✅ |

## 4. 검증 인프라 (자체 기준)

| ID | 요구사항 | 구현/검증 | 상태 |
|---|---|---|---|
| V-01 | 정적 분석으로 금지 API 0건 강제 | `verify_b5_2.py` 블록 1(AST) | ✅ |
| V-02 | 기능 요구 전수 자동 채점(100점) | `verify_b5_2.py` 블록 2~9 | ✅ |
| V-03 | 채점기가 자기 주장에 의존하지 않음 | CLI `subprocess` 실행 + 독립 BFS/도달성 구현 | ✅ |
| V-04 | 원샷 시연 러너 exit 0 | `demo.sh` 5단계 + 자체 채점 | ✅ |
| V-05 | 이종 모델 적대적 교차 심사 | `docs/AUDIT_REPORT.md` (gpt-5.4) | ✅ |
| V-06 | API 키 평문 0건 | `grep -rnE "sk-cody-live-[0-9A-Za-z]" .` | ✅ |

---

## 5. 변경 이력
| 날짜 | 내용 |
|---|---|
| 2026-12-02 | 최초 작성. 미션 원문 §2~§8 전체 요구를 R-01~R-28, B-01~B-07, Q-01~Q-05로 번호화 |
| 2026-12-02 | 교차 심사(gpt-5.4) 지적 반영 후 V-05 상태 갱신 |
