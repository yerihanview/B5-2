#!/usr/bin/env python3
"""B5-2 Mini Git — 엔트리 포인트.

실행:
    python main.py
    python3 main.py

별도 설치나 PYTHONPATH 설정 없이 루트에서 바로 실행된다(표준 라이브러리만 사용).
"""

from __future__ import annotations

import os
import sys

# `python3 /다른/경로/main.py`처럼 실행해도 같은 디렉터리의 패키지를 찾도록 보장한다.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from minigit.cli import run_repl  # noqa: E402  (sys.path 설정 뒤 import)


def main(argv: list[str] | None = None) -> int:
    """REPL을 실행하고 종료 코드를 돌려준다."""
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("-h", "--help"):
        print("사용법: python3 main.py  (또는 python main.py)")
        print("실행 후 mini-git> 프롬프트에서 명령을 입력합니다. HELP 로 명령 목록을 봅니다.")
        return 0
    return run_repl()


if __name__ == "__main__":
    sys.exit(main())
