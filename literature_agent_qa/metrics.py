from __future__ import annotations

from collections.abc import Iterable


def retrieval_recall_at_k(
    retrieved_ids: Iterable[str],
    relevant_ids: set[str],
    k: int,
) -> float:
    """
    Recall@K: fraction of relevant documents that appear in top-K positions.
    relevant_ids empty -> returns 1.0 (vacuous success; caller should skip).
    """
    rel = {r for r in relevant_ids if r}
    if not rel:
        return 1.0
    top = list(retrieved_ids)[:k]
    found = rel.intersection(top)
    return len(found) / len(rel)


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
