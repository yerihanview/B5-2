"""저장소(Repository): 커밋 저장소 · 브랜치 · HEAD · 역색인을 묶은 핵심 객체.

메모리 상에서만 동작한다(파일 영속성은 미션 범위 밖). 커밋은 hash를 키로 하는
딕셔너리에 보관하므로 O(1)로 조회된다.

DAG 보장은 두 겹이다. 첫째, `commit`/`merge`는 **이미 존재하는 커밋만** 부모로
연결하므로(항상 과거 노드 → 새 노드) 정상 경로에서는 순환이 만들어지지 않는다.
둘째, `graph.topological_order`가 정렬 후 남은 노드를 발견하면 `CycleError`를
발생시켜, 외부에서 `commits`를 직접 주입해 순환이 생긴 경우에도 잘못된 순서를
조용히 출력하지 않고 실패한다.
"""

from __future__ import annotations

import hashlib
import time
from typing import Dict, List, Optional, Tuple

from .commit import Commit
from .graph import ancestors as graph_ancestors
from .graph import shortest_path, topological_order
from .index import InvertedIndex
from .sorting import compare_by_author, compare_by_date, merge_sort

INITIAL_BRANCH = "main"
HASH_LENGTH = 8


class MiniGitError(Exception):
    """CLI에 그대로 보여 줄 표준 오류 메시지를 담는 예외."""


class Repository:
    """Mini Git 저장소 한 개.

    Attributes:
        commits: commit hash → Commit.
        branches: 브랜치 이름 → 브랜치가 가리키는 커밋 hash(아직 커밋이 없으면 None).
        current_branch: HEAD가 가리키는 브랜치 이름.
        user: 현재 작성자(author) 이름.
        index: 키워드·작성자 역색인.
    """

    def __init__(self) -> None:
        self.commits: Dict[str, Commit] = {}
        self.branches: Dict[str, Optional[str]] = {}
        self.current_branch: Optional[str] = None
        self.user: Optional[str] = None
        self.index = InvertedIndex()
        self._sequence = 0
        self._last_timestamp = 0.0

    # ── 초기화 / 상태 ────────────────────────────────────────────────────────

    @property
    def initialized(self) -> bool:
        """INIT이 끝나 저장소를 쓸 수 있는 상태인지."""
        return self.current_branch is not None and self.user is not None

    def init(self, user_name: str) -> None:
        """저장소를 초기화하고 main 브랜치와 현재 사용자를 설정한다."""
        if not user_name.strip():
            raise MiniGitError("Invalid args")
        self.commits = {}
        self.branches = {INITIAL_BRANCH: None}
        self.current_branch = INITIAL_BRANCH
        self.user = user_name
        self.index = InvertedIndex()
        self._sequence = 0
        self._last_timestamp = 0.0

    def set_user(self, user_name: str) -> None:
        """현재 작성자만 바꾼다(저장소는 유지). 다중 작성자 시나리오용 확장 명령."""
        if not self.initialized:
            raise MiniGitError("Not initialized. Run INIT <user_name>")
        if not user_name.strip():
            raise MiniGitError("Invalid args")
        self.user = user_name

    def head_hash(self) -> Optional[str]:
        """HEAD가 가리키는 커밋 hash(아직 커밋이 없으면 None)."""
        if self.current_branch is None:
            return None
        return self.branches.get(self.current_branch)

    def require_initialized(self) -> None:
        """저장소가 초기화되어 있지 않으면 표준 오류를 낸다."""
        if not self.initialized:
            raise MiniGitError("Not initialized. Run INIT <user_name>")

    # ── 커밋 생성 ────────────────────────────────────────────────────────────

    def _next_timestamp(self) -> float:
        """단조 증가 타임스탬프를 만든다(같은 초에 여러 커밋이 생겨도 순서 보존)."""
        now = time.time()
        if now <= self._last_timestamp:
            now = self._last_timestamp + 0.001
        self._last_timestamp = now
        return now

    def _make_hash(self, author: str, message: str, parents: Tuple[str, ...]) -> str:
        """세션 내 유일한 커밋 hash를 만든다(충돌 시 nonce를 올려 재시도).

        해시 재료는 (순번, 작성자, 메시지, 부모들)이다. 생성 시각을 넣지 않으므로
        같은 명령 열을 다시 실행하면 같은 hash가 나온다(재현 가능한 시연·검증).
        순번이 들어가므로 같은 메시지를 연속 커밋해도 충돌하지 않는다.
        """
        nonce = 0
        while True:
            raw = "|".join(
                [
                    str(self._sequence),
                    author,
                    message,
                    ",".join(parents),
                    str(nonce),
                ]
            )
            digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:HASH_LENGTH]
            if digest not in self.commits:
                self._sequence += 1
                return digest
            nonce += 1

    def commit(self, message: str) -> Commit:
        """현재 HEAD를 부모로 새 커밋을 만든다(최초 커밋은 부모가 없다)."""
        self.require_initialized()
        stripped = message.strip()
        if not stripped:
            raise MiniGitError("Invalid args")
        parent = self.head_hash()
        parents: Tuple[str, ...] = () if parent is None else (parent,)
        timestamp = self._next_timestamp()
        commit_hash = self._make_hash(self.user or "", stripped, parents)
        commit = Commit(
            hash=commit_hash,
            message=stripped,
            author=self.user or "",
            timestamp=timestamp,
            parents=parents,
        )
        self.commits[commit_hash] = commit
        self.branches[self.current_branch] = commit_hash  # type: ignore[index]
        self.index.add_commit(commit_hash, stripped, commit.author)
        return commit

    def merge(self, branch_name: str) -> Commit:
        """지정 브랜치의 HEAD를 두 번째 부모로 하는 병합 커밋을 만든다.

        fast-forward 없이 항상 2-부모 커밋을 만든다(미션 요구사항).
        """
        self.require_initialized()
        if branch_name not in self.branches:
            raise MiniGitError(f"Unknown branch: {branch_name}")
        if branch_name == self.current_branch:
            raise MiniGitError(f"Cannot merge a branch into itself: {branch_name}")
        current_head = self.head_hash()
        target_head = self.branches[branch_name]
        if current_head is None or target_head is None:
            raise MiniGitError("No commits yet")
        message = f"Merge branch '{branch_name}' into {self.current_branch}"
        timestamp = self._next_timestamp()
        parents: Tuple[str, ...] = (current_head, target_head)
        commit_hash = self._make_hash(self.user or "", message, parents)
        commit = Commit(
            hash=commit_hash,
            message=message,
            author=self.user or "",
            timestamp=timestamp,
            parents=parents,
        )
        self.commits[commit_hash] = commit
        self.branches[self.current_branch] = commit_hash  # type: ignore[index]
        self.index.add_commit(commit_hash, message, commit.author)
        return commit

    # ── 브랜치 ───────────────────────────────────────────────────────────────

    def create_branch(self, branch_name: str) -> None:
        """현재 HEAD 커밋을 가리키는 새 브랜치를 만든다."""
        self.require_initialized()
        if not branch_name.strip():
            raise MiniGitError("Invalid args")
        if branch_name in self.branches:
            raise MiniGitError(f"Branch already exists: {branch_name}")
        if self.head_hash() is None:
            raise MiniGitError("No commits yet")
        self.branches[branch_name] = self.head_hash()

    def switch(self, branch_name: str) -> None:
        """HEAD를 지정 브랜치로 옮긴다."""
        self.require_initialized()
        if branch_name not in self.branches:
            raise MiniGitError(f"Unknown branch: {branch_name}")
        self.current_branch = branch_name

    # ── 조회 ─────────────────────────────────────────────────────────────────

    def resolve(self, reference: str) -> str:
        """커밋 hash(또는 유일한 앞부분)를 전체 hash로 바꾼다."""
        if reference in self.commits:
            return reference
        matches = [h for h in self.commits if h.startswith(reference)]
        if len(matches) == 1:
            return matches[0]
        raise MiniGitError(f"Unknown commit: {reference}")

    def log(self) -> List[Commit]:
        """부모가 자식보다 먼저 나오는(위상 정렬) 전체 커밋 목록."""
        return [self.commits[h] for h in topological_order(self.commits)]

    def sorted_log(self, key: str) -> List[Commit]:
        """지정 기준으로 직접 구현한 안정 병합 정렬을 적용한 커밋 목록."""
        if key == "date":
            comparator = compare_by_date
        elif key == "author":
            comparator = compare_by_author
        else:
            raise MiniGitError("Invalid args")
        return merge_sort(self.log(), comparator)

    def path(self, reference_a: str, reference_b: str) -> Optional[List[str]]:
        """두 커밋의 무방향 최단 경로(사전순 타이브레이크). 없으면 None."""
        start = self.resolve(reference_a)
        target = self.resolve(reference_b)
        return shortest_path(self.commits, start, target)

    def ancestors(self, reference: str) -> List[Commit]:
        """커밋의 모든 조상을 위상 순서로 돌려준다(자기 자신 제외)."""
        commit_hash = self.resolve(reference)
        return [self.commits[h] for h in graph_ancestors(self.commits, commit_hash)]

    def search_keyword(self, keyword: str) -> List[Commit]:
        """키워드 역색인 검색 결과를 커밋 생성 순서(부모 먼저)로 돌려준다."""
        hits = self.index.search_keyword(keyword)
        return self._ordered(hits)

    def search_author(self, author: str) -> List[Commit]:
        """작성자 역색인 검색 결과를 커밋 생성 순서(부모 먼저)로 돌려준다."""
        hits = self.index.search_author(author)
        return self._ordered(hits)

    def _ordered(self, hashes: List[str]) -> List[Commit]:
        """역색인이 돌려준 hash 목록을 Commit 목록으로 바꾼다(해시맵 직접 조회, O(K)).

        역색인은 커밋 생성 순서대로 hash를 쌓고, 커밋은 항상 기존 커밋만 부모로
        가지므로 그 순서 자체가 "부모가 먼저" 조건을 만족한다. 따라서 검색 결과를
        돌려줄 때 전체 커밋 그래프를 다시 위상 정렬할 필요가 없다(결과 수 K에 비례).
        """
        return [self.commits[h] for h in hashes]

    def branches_at(self, commit_hash: str) -> List[str]:
        """해당 커밋을 가리키는 브랜치 이름 목록."""
        names: List[str] = []
        for name, head in self.branches.items():
            if head == commit_hash:
                names.append(name)
        return names

    def status_text(self) -> str:
        """저장소 현재 상태 요약(STATUS 확장 명령)."""
        self.require_initialized()
        head = self.head_hash()
        lines = [
            f"On branch: {self.current_branch}",
            f"HEAD: {head if head else '(no commits yet)'}",
            f"User: {self.user}",
            f"Branches: {len(self.branches)}",
            f"Commits: {len(self.commits)}",
            f"Index: {self.index.stats()}",
        ]
        for name, commit_hash in self.branches.items():
            marker = "*" if name == self.current_branch else " "
            lines.append(f" {marker} {name} -> {commit_hash if commit_hash else '(empty)'}")
        return "\n".join(lines)
