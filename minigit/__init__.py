"""B5-2 Mini Git — 커밋 그래프 기반 초소형 버전 관리 시스템.

모듈 구성
    commit      커밋 노드(자료구조)
    sorting     표준 정렬 API를 쓰지 않는 직접 구현 정렬(Merge/Quick/Insertion)
    index       역색인(키워드 → 커밋, 작성자 → 커밋)
    graph       위상 정렬·무방향 BFS 최단 경로·조상 탐색
    diff        LCS 기반 줄 단위 비교
    repository  저장소(커밋 저장소·브랜치·HEAD·역색인) 조작
    benchmark   정렬 알고리즘 성능 실측
    cli         REPL 명령 해석 및 출력

Python 3.10+ 표준 라이브러리만 사용한다.
"""

__all__ = [
    "commit",
    "sorting",
    "index",
    "graph",
    "diff",
    "repository",
    "benchmark",
    "cli",
]

__version__ = "1.0.0"
