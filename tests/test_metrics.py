from literature_agent_qa.metrics import jaccard, retrieval_recall_at_k


def test_recall_at_k():
    assert retrieval_recall_at_k(["a", "b", "c"], {"a", "d"}, k=2) == 0.5
    assert retrieval_recall_at_k([], {"a"}, k=10) == 0.0
    assert retrieval_recall_at_k(["a"], set(), k=10) == 1.0


def test_jaccard():
    assert jaccard({"1", "2"}, {"2", "3"}) == 1 / 3
