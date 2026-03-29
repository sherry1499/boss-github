from pathlib import Path

from literature_agent_qa.evaluate import run_full

ROOT = Path(__file__).resolve().parents[1]


def test_run_full_demo_response_passes_critical():
    report = run_full(
        ROOT / "examples" / "sample_agent_response.json",
        ROOT / "fixtures" / "qrels.json",
        ROOT / "fixtures" / "critical_cases.yaml",
        run_judge=False,
    )
    assert report["recall_at_10"] == 1.0
    assert report["citation_audit"]["verifiable_rate"] == 1.0
    tc01 = next(c for c in report["critical_cases"] if c["id"] == "TC-01_milestone_review")
    assert tc01["passed"] is True


def test_empty_retrieval_case():
    report = run_full(
        ROOT / "examples" / "sample_agent_response_empty_retrieval.json",
        ROOT / "fixtures" / "qrels.json",
        ROOT / "fixtures" / "critical_cases.yaml",
        run_judge=False,
    )
    tc02 = next(c for c in report["critical_cases"] if c["id"] == "TC-02_no_hallucination_empty_field")
    assert tc02["passed"] is True
