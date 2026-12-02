"""커밋 그래프 알고리즘: 위상 정렬 · 무방향 최단 경로 · 조상 탐색.

커밋 그래프에는 부모 간선(parent ← child)만 존재하며 순환이 없다(DAG).
이 모듈은 세 가지 알고리즘을 제공한다.

1. `topological_order` — 부모가 자식보다 먼저 나오는 순서(LOG 기본 출력).
   Kahn 알고리즘에서 "준비된 노드"를 (timestamp, hash) 최소값으로 골라
   같은 그래프라면 항상 같은 결과가 나오게 한다(결정적).
2. `shortest_path` — 커밋-부모 연결을 **무방향 간선**으로 본 BFS 최단 경로.
   간선 수가 최소인 경로가 여러 개면 `"h1->h2->..."` 문자열이 사전순으로
   가장 작은 경로를 고른다.
3. `ancestors` — 한 커밋에서 부모 방향으로 도달 가능한 모든 조상.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .commit import Commit

Path = Tuple[str, ...]


class CycleError(ValueError):
    """커밋 그래프에 순환이 있어 위상 정렬이 불가능할 때 발생한다.

    저장소 API(`Repository.commit/merge`)는 항상 기존 HEAD를 부모로만 연결하므로
    정상 경로에서는 발생하지 않는다. 외부에서 만든 상태를 주입했을 때 조용히
    잘못된 순서를 내지 않고 즉시 실패하도록 하기 위한 방어 장치다.
    """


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


def _earliest_index(ready: Sequence[str], commits: Dict[str, Commit]) -> int:
    """준비 집합에서 (timestamp, hash)가 가장 작은 원소의 인덱스를 찾는다."""
    best_index = 0
    best = commits[ready[0]]
    for index in range(1, len(ready)):
        candidate = commits[ready[index]]
        if candidate.timestamp < best.timestamp:
            best_index = index
            best = candidate
        elif candidate.timestamp == best.timestamp and candidate.hash < best.hash:
            best_index = index
            best = candidate
    return best_index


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

    ready: List[str] = []
    for commit_hash in commits:
        if remaining_parents[commit_hash] == 0:
            ready.append(commit_hash)

    order: List[str] = []
    while ready:
        pick = _earliest_index(ready, commits)
        node = ready[pick]
        # 리스트에서 O(1)로 제거(순서는 어차피 매번 다시 고르므로 무관).
        ready[pick] = ready[-1]
        ready.pop()
        order.append(node)
        for child in children.get(node, []):
            remaining_parents[child] -= 1
            if remaining_parents[child] == 0:
                ready.append(child)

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

    # 2단계: 층을 순서대로 훑으며 각 노드의 "사전순 최소 최단 경로"를 확정한다.
    # 한 층의 최적 경로는 바로 아래 층의 확정된 최적 경로에만 의존하므로
    # 층 단위 계산만으로 전역 사전순 최소 경로가 보장된다.
    best: Dict[str, Path] = {start: (start,)}
    limit = distance[target]
    for depth in range(1, limit + 1):
        for node in layers[depth]:
            chosen: Optional[Path] = None
            for neighbour in _neighbours(commits, children, node):
                if distance.get(neighbour) != depth - 1 or neighbour not in best:
                    continue
                candidate = best[neighbour] + (node,)
                if chosen is None or _path_less(candidate, chosen):
                    chosen = candidate
            if chosen is not None:
                best[node] = chosen
    return list(best[target])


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
