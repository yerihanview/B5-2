"""역색인(Inverted Index) 구현.

커밋 메시지를 공백 기준으로 나누고 소문자로 정규화한 토큰을 키로,
해당 토큰이 등장한 커밋 hash 목록을 값으로 저장한다. 작성자 이름도 같은 방식으로
색인한다. 검색은 전체 커밋 순회(O(N))가 아니라 색인 조회(O(1) + 결과 수)로 끝난다.

색인 키 정규화 규칙
    - 메시지: `message.lower().split()` 토큰.
      토큰 양끝의 문장부호(.,!?;:'"()[]{}`)는 떼어 낸다.
      "Add login," 처럼 붙은 쉼표 때문에 `login` 검색이 실패하지 않게 하기 위함이다.
    - 작성자: `author.strip().lower()`(대소문자 무시 검색).
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Set

#: 토큰 양끝에서 제거할 문장부호
_TRIM_CHARS = " \t.,!?;:'\"()[]{}<>"


def normalize_text(value: str) -> str:
    """작성자/키워드 비교용 정규화(소문자 + 양끝 공백 제거)."""
    return value.strip().lower()


def tokenize(message: str) -> List[str]:
    """커밋 메시지를 키워드 토큰 목록으로 바꾼다.

    공백 기준 분리 후 소문자 정규화하고, 양끝 문장부호를 제거한다.
    빈 토큰은 버리고, 같은 커밋에서 중복 등장한 토큰은 한 번만 남긴다.
    """
    tokens: List[str] = []
    seen: Dict[str, bool] = {}
    for raw in message.lower().split():
        token = raw.strip(_TRIM_CHARS)
        if not token or token in seen:
            continue
        seen[token] = True
        tokens.append(token)
    return tokens


class InvertedIndex:
    """키워드/작성자 → 커밋 hash 역색인.

    Attributes:
        keyword_index: 키워드 토큰 → 커밋 hash 목록(색인 순서 유지).
        author_index: 정규화된 작성자 이름 → 커밋 hash 목록.
        _keyword_sets: keyword_index의 중복 확인용 보조 집합.
        _author_sets: author_index의 중복 확인용 보조 집합.
    """

    def __init__(self) -> None:
        self.keyword_index: Dict[str, List[str]] = {}
        self.author_index: Dict[str, List[str]] = {}
        self._keyword_sets: Dict[str, Set[str]] = {}
        self._author_sets: Dict[str, Set[str]] = {}

    def add_commit(self, commit_hash: str, message: str, author: str) -> None:
        """커밋 하나를 두 색인에 등록한다(커밋 생성 시 호출)."""
        for token in tokenize(message):
            self._append(self.keyword_index, self._keyword_sets, token, commit_hash)
        self._append(self.author_index, self._author_sets, normalize_text(author), commit_hash)

    def search_keyword(self, keyword: str) -> List[str]:
        """키워드가 메시지에 포함된 커밋 hash 목록을 돌려준다.

        키워드가 여러 단어면 모든 단어를 포함하는 커밋만 돌려준다(AND).
        """
        terms = tokenize(keyword)
        if not terms:
            return []
        # 첫 단어의 색인 결과를 후보로 삼고, 나머지 단어 색인과 교집합한다.
        result = list(self.keyword_index.get(terms[0], []))
        for term in terms[1:]:
            other = self.keyword_index.get(term, [])
            result = _intersect(result, other)
        return result

    def search_author(self, author: str) -> List[str]:
        """작성자 이름으로 커밋 hash 목록을 돌려준다(대소문자 무시)."""
        return list(self.author_index.get(normalize_text(author), []))

    @staticmethod
    def _append(table: Dict[str, List[str]], seen: Dict[str, Set[str]], key: str, value: str) -> None:
        """색인 목록에 값을 중복 없이 덧붙인다(중복 확인은 보조 집합으로 O(1))."""
        bucket = table.get(key)
        if bucket is None:
            table[key] = [value]
            seen[key] = {value}
            return
        known = seen[key]
        if value not in known:
            bucket.append(value)
            known.add(value)

    def stats(self) -> str:
        """색인 규모 요약 문자열(진단·시연용)."""
        return (
            f"keywords={len(self.keyword_index)}, "
            f"authors={len(self.author_index)}, "
            f"postings={self._posting_count()}"
        )

    def _posting_count(self) -> int:
        total = 0
        for bucket in self.keyword_index.values():
            total += len(bucket)
        return total


def _intersect(left: Iterable[str], right: Iterable[str]) -> List[str]:
    """두 목록의 교집합을 왼쪽 목록의 순서로 돌려준다(집합 연산)."""
    right_set = set(right)
    out: List[str] = []
    for item in left:
        if item in right_set:
            out.append(item)
    return out
