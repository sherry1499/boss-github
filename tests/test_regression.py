from literature_agent_qa.evaluate import compare_to_baseline


def test_compare_to_baseline_no_regression():
    current = {
        "recall_at_10": 0.98,
        "citation_audit": {"verifiable_rate": 0.99},
    }
    baseline = {
        "recall_at_10": 1.0,
        "citation_audit": {"verifiable_rate": 1.0},
    }
    r = compare_to_baseline(
        current,
        baseline,
        tolerances={"recall_at_10": 0.03, "verifiable_rate": 0.02},
    )
    assert r["ok"] is True


def test_compare_detects_regression():
    current = {"recall_at_10": 0.5, "citation_audit": {"verifiable_rate": 0.9}}
    baseline = {"recall_at_10": 1.0, "citation_audit": {"verifiable_rate": 1.0}}
    r = compare_to_baseline(current, baseline, tolerances={"recall_at_10": 0.03, "verifiable_rate": 0.02})
    assert r["ok"] is False
    assert r["regressions"]
