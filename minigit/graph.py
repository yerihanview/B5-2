"""커밋 그래프 알고리즘: 위상 정렬 · 무방향 최단 경로 · 조상 탐색.

커밋 그래프에는 부모 간선(parent ← child)만 존재하며 순환이 없다(DAG).
이 모듈은 세 가지 알고리즘을 제공한다.

1. `topological_order` — 부모가 자식보다 먼저 나오는 순서(LOG 기본 출력).
   Kahn 알고리즘에서 "준비된 노드"를 (timestamp, hash) 최소값으로 골라
   같은 그래프라면 항상 같은 결과가 나오게 한다(결정적). 준비 노드는 직접
   구현한 최소 힙(`_MinHeap`)에 담아 꺼내므로 O((V + E) log V)다.
2. `shortest_path` — 커밋-부모 연결을 **무방향 간선**으로 본 BFS 최단 경로.
   간선 수가 최소인 경로가 여러 개면 `"h1->h2->..."` 문자열이 사전순으로
   가장 작은 경로를 고른다. 각 노드에는 직전 노드 포인터만 저장하므로
   공간은 O(V)다(같은 거리 후보가 여럿일 때만 경로 문자열을 비교한다).
3. `ancestors` — 한 커밋에서 부모 방향으로 도달 가능한 모든 조상.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .commit import Commit

Path = Tuple[str, ...]

#: 최소 힙에 담는 항목 — (timestamp, hash) 튜플 비교로 우선순위를 정한다.
HeapItem = Tuple[float, str]


class CycleError(ValueError):
    """커밋 그래프에 순환이 있어 위상 정렬이 불가능할 때 발생한다.

    저장소 API(`Repository.commit/merge`)는 항상 기존 HEAD를 부모로만 연결하므로
    정상 경로에서는 발생하지 않는다. 외부에서 만든 상태를 주입했을 때 조용히
    잘못된 순서를 내지 않고 즉시 실패하도록 하기 위한 방어 장치다.
    """


class _MinHeap:
    """`(timestamp, hash)` 최소 힙을 직접 구현한 것.

    표준 라이브러리 `heapq`를 쓰지 않고 배열 기반 이진 힙을 손으로 구현했다
    (미션의 "알고리즘 직접 구현" 취지 유지). push/pop 모두 O(log n)이다.

    Attributes:
        _items: 힙 불변식(부모 ≤ 자식)을 만족하는 (timestamp, hash) 목록.
    """

    def __init__(self) -> None:
        self._items: List[HeapItem] = []

    def __len__(self) -> int:
        return len(self._items)

    def push(self, timestamp: float, commit_hash: str) -> None:
        """항목을 넣고 위로 올리며 힙 불변식을 회복한다."""
        items = self._items
        items.append((timestamp, commit_hash))
        child = len(items) - 1
        while child > 0:
            parent = (child - 1) // 2
            if items[parent] <= items[child]:
                break
            items[parent], items[child] = items[child], items[parent]
            child = parent

    def pop(self) -> HeapItem:
        """가장 작은 항목을 꺼내고 아래로 내리며 힙 불변식을 회복한다."""
        items = self._items
        if not items:
            raise IndexError("pop from empty heap")
        top = items[0]
        last = items.pop()
        if items:
            items[0] = last
            self._sift_down()
        return top

    def _sift_down(self) -> None:
        """루트에 놓인 마지막 항목을 자식과 비교해 제자리로 내린다."""
        items = self._items
        parent = 0
        while True:
            left = 2 * parent + 1
            right = left + 1
            smallest = parent
            if left < len(items) and items[left] < items[smallest]:
                smallest = left
            if right < len(items) and items[right] < items[smallest]:
                smallest = right
            if smallest == parent:
                break
            items[parent], items[smallest] = items[smallest], items[parent]
            parent = smallest


def _children_map(commits: Dict[str, Commit]) -> Dict[str, List[str]]:
    """부모 hash → 자식 hash 목록 맵을 만든다(위상 정렬·무방향 탐색용)."""
    children: Dict[str, List[str]] = {}
    for commit_hash, commit in commits.items():
        for parent in commit.parents:
            if parent in commits:
                children.setdefault(parent, []).append(commit_hash)
    return children


def _neighbours(commits: Dict[str, Commit], children: Dict[str, List[str]], node: str) -> List[str]:
    """무방향 그래프 기준 이웃(부모 + 자식) 목록."""
    out: List[str] = []
    for parent in commits[node].parents:
        if parent in commits:
            out.append(parent)
    for child in children.get(node, []):
        out.append(child)
    return out


def topological_order(commits: Dict[str, Commit]) -> List[str]:
    """부모가 항상 자식보다 먼저 나오는 커밋 hash 순서를 돌려준다.

    Args:
        commits: commit hash → Commit 매핑.

    Returns:
        위상 정렬된 hash 리스트. 커밋이 없으면 빈 리스트.
    """
    if not commits:
        return []
    children = _children_map(commits)

    # 남은 부모 수(진입 차수)를 센다.
    remaining_parents: Dict[str, int] = {}
    for commit_hash, commit in commits.items():
        remaining_parents[commit_hash] = len([p for p in commit.parents if p in commits])

    # 준비된 노드는 최소 힙에 넣어 (timestamp, hash) 최소값을 O(log V)에 꺼낸다.
    ready = _MinHeap()
    for commit_hash, commit in commits.items():
        if remaining_parents[commit_hash] == 0:
            ready.push(commit.timestamp, commit_hash)

    order: List[str] = []
    while len(ready) > 0:
        _timestamp, node = ready.pop()
        order.append(node)
        for child in children.get(node, []):
            remaining_parents[child] -= 1
            if remaining_parents[child] == 0:
                ready.push(commits[child].timestamp, child)

    if len(order) != len(commits):
        # 남은 노드가 있다는 것은 남은 부모가 서로를 기다리는 순환 구조라는 뜻이다.
        # 조용히 뒤에 붙이면 "부모가 먼저" 규칙이 깨지므로 명시적으로 실패한다.
        placed = set(order)
        remaining = [commit_hash for commit_hash in commits if commit_hash not in placed]
        raise CycleError(f"Commit graph is not a DAG (cycle among {len(remaining)} commits)")
    return order


def path_string(path: Sequence[str]) -> str:
    """경로를 사전순 비교의 기준이 되는 `h1->h2->...` 문자열로 만든다."""
    return "->".join(path)


def _path_less(left: Path, right: Path) -> bool:
    """경로 문자열 기준 사전순 비교(left가 더 작으면 True).

    요구사항이 "`hash1->hash2->...` 문자열로 만들었을 때 사전순"으로 정의되어
    있으므로, 튜플이 아니라 실제 문자열 비교를 그대로 쓴다.
    """
    return path_string(left) < path_string(right)


def _path_through(parent_of: Dict[str, Optional[str]], node: str) -> List[str]:
    """직전 노드 포인터를 따라 start → node 경로를 복원한다.

    각 노드에 전체 경로 튜플을 들고 다니지 않고 포인터만 저장하므로 공간은 O(V)다.
    """
    path: List[str] = []
    current: Optional[str] = node
    while current is not None:
        path.append(current)
        current = parent_of[current]
    path.reverse()
    return path


def shortest_path(commits: Dict[str, Commit], start: str, target: str) -> Optional[List[str]]:
    """두 커밋 사이의 무방향 최단 경로를 돌려준다.

    간선 수가 최소인 경로를 찾고, 동일 길이 경로가 여러 개면 경로 문자열이
    사전순으로 가장 작은 것을 고른다.

    Args:
        commits: commit hash → Commit 매핑.
        start: 출발 커밋 hash.
        target: 도착 커밋 hash.

    Returns:
        hash 리스트(출발 → 도착). 경로가 없으면 None.
    """
    if start not in commits or target not in commits:
        return None
    if start == target:
        return [start]

    children = _children_map(commits)

    # 1단계: BFS로 시작점에서의 거리와 층(layer)을 구한다.
    distance: Dict[str, int] = {start: 0}
    layers: List[List[str]] = [[start]]
    while True:
        current_layer = layers[-1]
        next_layer: List[str] = []
        for node in current_layer:
            for neighbour in _neighbours(commits, children, node):
                if neighbour not in distance:
                    distance[neighbour] = distance[node] + 1
                    next_layer.append(neighbour)
        if not next_layer:
            break
        layers.append(next_layer)
        if target in distance:
            break

    if target not in distance:
        return None

    # 2단계: 층을 순서대로 훑으며 각 노드의 "사전순 최소 최단 경로"의 직전 노드만 확정한다.
    # 한 층의 최적 경로는 바로 아래 층의 확정된 최적 경로에만 의존하므로
    # 층 단위 계산만으로 전역 사전순 최소 경로가 보장된다.
    parent_of: Dict[str, Optional[str]] = {start: None}
    limit = distance[target]
    for depth in range(1, limit + 1):
        for node in layers[depth]:
            chosen: Optional[str] = None
            for neighbour in _neighbours(commits, children, node):
                if distance.get(neighbour) != depth - 1 or neighbour not in parent_of:
                    continue
                if chosen is None:
                    chosen = neighbour
                    continue
                # 같은 거리의 직전 후보가 여럿일 때만 경로를 복원해 사전순을 비교한다.
                candidate = _path_through(parent_of, neighbour) + [node]
                current_best = _path_through(parent_of, chosen) + [node]
                if _path_less(candidate, current_best):
                    chosen = neighbour
            if chosen is not None:
                parent_of[node] = chosen
    return _path_through(parent_of, target)


def ancestors(commits: Dict[str, Commit], commit_hash: str) -> List[str]:
    """한 커밋의 모든 조상(부모 방향 도달 가능 커밋)을 위상 순서로 돌려준다.

    자기 자신은 포함하지 않는다. 결과는 `topological_order`의 부분 순서이므로
    조상들 사이에서도 부모가 자식보다 먼저 나온다.
    """
    if commit_hash not in commits:
        return []
    found: Dict[str, bool] = {}
    stack: List[str] = [commit_hash]
    while stack:
        node = stack.pop()
        for parent in commits[node].parents:
            if parent in commits and parent not in found:
                found[parent] = True
                stack.append(parent)
    result: List[str] = []
    for node in topological_order(commits):
        if node in found:
            result.append(node)
    return result
