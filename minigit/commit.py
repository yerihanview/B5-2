"""커밋 노드(Commit) 정의.

Git의 커밋 하나는 `hash`, `message`, `author`, `timestamp`, `parents` 다섯 개의
최소 필드로 표현된다. 부모는 0개(최초 커밋) 이상(병합 커밋은 2개)일 수 있으며,
부모를 따라 올라가면 절대 순환하지 않는 방향성 비순환 그래프(DAG)가 만들어진다.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

#: 사람이 읽는 타임스탬프 표기 (예: 2026-12-02 10:22:01)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True, slots=True)
class Commit:
    """커밋 그래프의 한 노드.

    Attributes:
        hash: 세션 내에서 유일한 커밋 식별자(8자리 16진 문자열).
        message: 커밋 메시지 원문.
        author: 커밋을 만든 사용자 이름.
        timestamp: 생성 시각(epoch seconds, float). 정렬 기준으로 사용한다.
        parents: 부모 커밋 hash 튜플. 최초 커밋은 빈 튜플, 병합 커밋은 2개.
    """

    hash: str
    message: str
    author: str
    timestamp: float
    parents: tuple[str, ...] = ()

    def date_str(self) -> str:
        """타임스탬프를 로컬 시간대의 `YYYY-MM-DD HH:MM:SS` 문자열로 돌려준다."""
        return datetime.fromtimestamp(self.timestamp).strftime(DATE_FORMAT)

    def short(self) -> str:
        """목록 출력에 쓰는 한 줄 요약(`hash: message`)을 돌려준다."""
        return f"{self.hash}: {self.message}"

    def is_root(self) -> bool:
        """부모가 없는 최초 커밋인지 여부."""
        return len(self.parents) == 0

    def is_merge(self) -> bool:
        """부모가 둘 이상인 병합 커밋인지 여부."""
        return len(self.parents) >= 2
