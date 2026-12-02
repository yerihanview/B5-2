# B5-2 내부 검증 기록 (INTERNAL TEST REPORT)

> 이 문서는 제출자가 자기 산출물을 점검한 기록이다. **평가 판정의 근거가 아니라 개발 이력**이다.
> 판정은 `test/verify_b5_2.py`(기계 채점)와 `docs/AUDIT_REPORT.md`(이종 모델 심사)가 맡는다.

---

## 1. 최종 검증 결과

| 명령 | 결과 | 확인 시점 |
|---|---|---|
| `python3 test/verify_b5_2.py` | **TOTAL 100/100 — ALL PASS**, exit 0 | 2026-12-02 |
| `bash demo.sh --non-interactive` | **exit 0** (5단계 + 자체 채점) | 2026-12-02 |
| `grep -rnE "sk-cody-live-[0-9A-Za-z]" .` | **0건** | 2026-12-02 |

### 1-1. 채점 블록별 결과
| 블록 | 내용 | 배점 | 결과 |
|---|---|---:|---|
| 1 | 산출물·정적 규칙(AST로 `sorted()`/`.sort()`/그래프 라이브러리 0건) | 14 | PASS |
| 2 | 기본 명령·커밋 구조(hash 유일·DAG·2-부모 merge) | 15 | PASS |
| 3 | LOG 위상 정렬(부모 선행) | 10 | PASS |
| 4 | LOG 정렬 옵션 + 안정 정렬 검증 | 10 | PASS |
| 5 | PATH(최단·사전순 타이브레이크·`No path`) | 15 | PASS |
| 6 | ANCESTORS(독립 도달성 대조) | 10 | PASS |
| 7 | 역색인(keyword/author, 검색은 결과 수 K에 비례) | 10 | PASS |
| 8 | CLI 규칙·오류 문구 표준 목록 | 6 | PASS |
| 9 | 보너스 3종(diff·merge·benchmark) | 10 | PASS |
| **합계** | | **100** | **ALL PASS** |

---

## 2. 무인 생성 파이프라인(pipeline/generate.py) 실행과 초안 결함

`pipeline/generate.py`는 `docs/ORDER_SHEET.md`와 `docs/MISSION.md`를 코디세이 API에 주입해
문서·코드 초안을 `pipeline/drafts/`에 만든다(초안은 커밋하지 않음). 실행 로그는
`pipeline/runs/*.json`에 남으며 API 키는 기록하지 않는다.

| 작업 | 모델 | 결과 | 발견한 결함 | 조치 |
|---|---|---|---|---|
| `readme` | `gpt-5.4-mini`(주력 `claude-sonnet-4` 504 타임아웃 후 폴백) | 112줄 초안 | 섹션은 맞으나 "설계 결정·한계"가 없고 hash·검증 수치가 비어 있음 | 사람이 실제 실행값으로 재작성 |
| `demo_scenario` | `claude-sonnet-4` | 296줄에서 **문장 중간 절단** | `max_tokens` 상한 도달로 마지막 문장이 깨짐 | 실제 실행 출력으로 재작성 |
| `diff_module` | `claude-sonnet-4` | 263줄에서 **문자열 리터럴 중간 절단** | 그대로 실행하면 `SyntaxError: unterminated string literal` | LCS·접두/접미 절단 설계만 채택하고 인터페이스를 단순화해 재작성 |
| `submission` | `claude-sonnet-4` | 57줄 완성 | 제출 서약 문구는 유효, 검증 결과 표가 비어 있음 | 실제 점수(100/100)·심사 결과(96/100)로 채움 |

### 2-1. 실행으로 확인한 초안 결함
```text
$ python3 - <<'PY'
  ... importlib로 pipeline/drafts/diff_module/minigit/diff.py 로드 ...
PY
SyntaxError: unterminated string literal (detected at line 263)
```
- 원인: 생성 응답이 `max_tokens`(3,000)에서 끊겨 파일 마지막 문자열이 닫히지 않았다.
- 교훈: **생성 결과는 실행해 보기 전까지 산출물이 아니다.** 초안은 `drafts/`에 격리하고,
  저장소의 공식 모듈은 사람이 검토·보정한 코드만 둔다.

### 2-2. 보정 방침
1. 초안의 **설계 아이디어**(LCS + 공통 접두·접미 절단, 근사 모드 표시)는 채택했다.
2. 초안의 **인터페이스**(줄 번호를 담은 `DiffLine` 데이터클래스, 헤더 형식)는 미션 요구
   (추가/삭제/공통 구분)보다 과하고 CLI 출력 계약과 어긋나 단순화했다.
3. 절단된 파일을 이어 붙이지 않고, 같은 알고리즘을 처음부터 다시 작성해 채점기로 검증했다.

---

## 3. 회귀 점검 이력

| 회차 | 발견 | 수정 | 재검증 |
|---|---|---|---|
| 1 | 채점기 자체 버그: 다이아몬드 그래프에서 조상 재방문을 순환으로 오판 | 방문 집합 재방문 허용 + timestamp 단조성 검사 | 블록 2 PASS |
| 2 | `root → merge` 기대값 계산에서 문자열을 문자 단위로 join | 후보 경로 목록에서 문자열 최소 선택 | 블록 5 PASS |
| 3 | 정적 검사가 `pipeline/drafts/`의 절단 파일까지 파싱 | 초안 디렉터리 제외(중간 산출물) | 블록 1 PASS |
| 4 | 심사 지적: 순환 시 남은 노드를 조용히 덧붙임 | `CycleError` 발생으로 변경, CLI 문구 추가 | 블록 3·8 PASS |
| 5 | 심사 지적: 오류 문구 일관성 검증 부재 | 채점기 블록 8에 AST 문구 검사 추가 | 블록 8 PASS |
| 6 | 심사 지적: DIFF 오류 경로 추측 | `error.filename` 사용으로 단순화 | 블록 9 PASS |

---

## 4. 남은 위험

| 위험 | 영향 | 완화 |
|---|---|---|
| hash 8자리 축약 충돌 | 이론상 동일 hash 재사용 | 충돌 시 nonce 재시도, 채점기 40회 연속 커밋 검사 |
| 매우 큰 파일 diff | DP 메모리 폭증 | 셀 수 400만 초과 시 근사 모드 + 출력에 명시 |
| 삽입 정렬 벤치마크 | n이 크면 측정 시간 폭증 | n ≤ 4000만 측정, 초과분은 표에 "skipped" 표기 |
| 실행 불가 환경의 심사자 | DAG·문구 판정이 해석에 의존 | 실행 증거를 `docs/AUDIT_REPORT.md` §4에 첨부 |
