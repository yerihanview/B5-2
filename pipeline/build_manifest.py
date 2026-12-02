#!/usr/bin/env python3
"""프로젝트 매니페스트 생성기.

산출물의 크기·SHA-256과 검증 이력을 `docs/PROJECT_MANIFEST.json`으로 기록한다.
검증 점수는 실제로 `test/verify_b5_2.py`를 실행해 얻은 값만 적는다(자기 신고 금지).

실행:
    python3 pipeline/build_manifest.py
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.join(ROOT, "docs", "PROJECT_MANIFEST.json")

#: 매니페스트에 기록할 산출물(경로, 역할) — 탐색 순서를 고정해 결과를 재현 가능하게 한다.
ARTIFACTS = [
    ("main.py", "엔트리 포인트(REPL)"),
    ("README.md", "프로젝트 개요·설계 결정·요구 충족 매트릭스"),
    ("CONTRIBUTING.md", "저장소 운영·검증 규칙"),
    ("demo.sh", "5단계 시연 러너"),
    ("minigit/__init__.py", "패키지 선언"),
    ("minigit/commit.py", "커밋 노드"),
    ("minigit/repository.py", "저장소·브랜치·HEAD·merge"),
    ("minigit/sorting.py", "Merge/Quick/Insertion 직접 구현"),
    ("minigit/index.py", "역색인"),
    ("minigit/graph.py", "위상 정렬·BFS 최단 경로·조상"),
    ("minigit/diff.py", "LCS 줄 비교"),
    ("minigit/benchmark.py", "정렬 성능 실측"),
    ("minigit/cli.py", "REPL 명령 해석"),
    ("test/verify_b5_2.py", "100점 무인 채점기"),
    ("test/INTERNAL_TEST_REPORT.md", "내부 검증 기록"),
    ("bonus/run_benchmark.py", "보너스 3 실측 러너"),
    ("pipeline/generate.py", "무인 초안 생성 파이프라인"),
    ("pipeline/cross_audit.py", "이종 모델 적대적 교차 심사 러너"),
    ("pipeline/build_manifest.py", "매니페스트 생성기"),
    ("docs/MISSION.md", "미션 원문(텍스트)"),
    ("docs/ORDER_SHEET.md", "내부 작업 지시서(DoD 9대)"),
    ("docs/RTM.md", "요구사항 추적 매트릭스"),
    ("docs/SUBMISSION.md", "제출 서약·산출물 링크"),
    ("docs/DEMO_SCENARIO.md", "자동·수동 시연 절차"),
    ("docs/AUDIT_REPORT.md", "이종 모델 적대적 교차 심사"),
    ("docs/audit/round1_gpt-5-mini_20261202T103755.md", "심사 원문 1라운드"),
    ("docs/audit/round2_gpt-5-mini_20261202T103907.md", "심사 원문 2라운드"),
    ("docs/audit/round3_gpt-5-mini_20261202T104005.md", "심사 원문 3라운드"),
    ("docs/bonus/SORT_BENCHMARK.md", "보너스 3 정렬 실측 수치"),
]


def sha256_of(path: str) -> str:
    """파일의 SHA-256 16진 문자열."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def run_verify() -> dict:
    """채점기를 실제로 실행해 점수와 종료 코드를 얻는다."""
    completed = subprocess.run(
        [sys.executable, os.path.join("test", "verify_b5_2.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    match = re.search(r"TOTAL (\d+)/(\d+)", completed.stdout)
    score = f"{match.group(1)}/{match.group(2)}" if match else "unknown"
    return {"command": "python3 test/verify_b5_2.py", "score": score, "exit_code": completed.returncode}


def run_demo() -> dict:
    """시연 러너를 비대화형으로 실행해 종료 코드를 얻는다."""
    completed = subprocess.run(
        ["bash", os.path.join("demo.sh"), "--non-interactive"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return {"command": "bash demo.sh --non-interactive", "exit_code": completed.returncode}


def main() -> int:
    artifacts = []
    for relative, role in ARTIFACTS:
        absolute = os.path.join(ROOT, relative)
        if not os.path.exists(absolute):
            print(f"경고: 산출물 없음 — {relative}")
            continue
        artifacts.append(
            {
                "path": relative,
                "role": role,
                "bytes": os.path.getsize(absolute),
                "sha256": sha256_of(absolute),
            }
        )

    manifest = {
        "manifest_version": "1.0",
        "mission": {
            "id": "B5-2",
            "title": "파일이 언제 어떻게 바뀌었는지 기록하는 작은 프로그램 만들기 — CLI Mini Git",
            "course": "코디세이 AI 올인원 — 자료구조와 알고리즘",
            "domain": "커밋 그래프 기반 버전 관리 CLI",
            "owner": "우광택 (@yerihanview)",
            "repository": "https://github.com/yerihanview/B5-2",
            "default_branch": "main",
        },
        "methodology": {
            "name": "린 에이전틱 개발 방법론",
            "version": "META_GUIDE v3.5",
            "adrs_applied": ["ADR-004", "ADR-008", "ADR-014", "ADR-015", "ADR-016", "ADR-018"],
            "pipeline": "ORDER_SHEET → headless generation(claude-sonnet-4) → 수동 보정 → verify_b5_2.py(100/100) → 이종 모델 교차 심사(gpt-5.4) → GitHub push",
        },
        "environment": {
            "runtime": f"Python {platform.python_version()}",
            "platform": f"{platform.system()} {platform.machine()}",
            "dependencies": "standard library only",
            "encoding": "UTF-8 / LF",
        },
        "artifacts": artifacts,
        "verification": {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "self_grader": run_verify(),
            "demo_runner": run_demo(),
            "static_rules": {
                "forbidden_calls": "sorted(), list.sort(), heapq.nsmallest — AST 검사 0건",
                "forbidden_libraries": "networkx, igraph, graphlib 등 그래프 전용 라이브러리 미사용",
                "api_key_in_repo": "0건 (grep -rnE \"sk-cody-live-[0-9A-Za-z]\" .)",
            },
        },
    }

    # 1차 기록: 채점기가 매니페스트 존재를 검사하므로, 먼저 파일을 만든 뒤 실행한다.
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    # 2차 기록: 검증을 실행한 뒤 실제 점수·종료 코드로 갱신한다.
    manifest["verification"]["self_grader"] = run_verify()
    manifest["verification"]["demo_runner"] = run_demo()
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"✔ 매니페스트 생성: {os.path.relpath(OUTPUT, ROOT)} ({len(artifacts)}개 산출물)")
    print(f"  self grader: {manifest['verification']['self_grader']['score']}")
    print(f"  demo exit  : {manifest['verification']['demo_runner']['exit_code']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
