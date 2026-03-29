from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .citation_audit import audit_citations, citation_retrieval_jaccard
from .loaders import agent_response_from_json, load_critical_cases, load_qrels
from .metrics import retrieval_recall_at_k
from .protocols import AgentResponse


@dataclass
class CaseEvaluation:
    case_id: str
    passed: bool
    checks: dict[str, Any]
    message: str = ""


@dataclass
class RunReport:
    query_id: str
    recall_at_10: float
    citation_audit: dict[str, Any]
    retrieval_citation_jaccard: float
    judge: dict[str, Any] | None = None
    critical: list[CaseEvaluation] = field(default_factory=list)


def evaluate_response(
    resp: AgentResponse,
    qrels: dict[str, set[str]],
    k: int = 10,
    run_judge: bool = False,
) -> RunReport:
    rel = qrels.get(resp.query_id, set())
    ordered = [d.doc_id for d in resp.retrieved if d.doc_id]
    recall = retrieval_recall_at_k(ordered, rel, k)
    audit = audit_citations(resp)
    jac = citation_retrieval_jaccard(resp)

    judge_info: dict[str, Any] | None = None
    if run_judge:
        from .llm_judge import judge_response

        jr = judge_response(resp)
        judge_info = {
            "skipped": jr.skipped,
            "error": jr.error,
            "overall": jr.overall(),
            "scores": jr.scores,
        }

    return RunReport(
        query_id=resp.query_id,
        recall_at_10=recall,
        citation_audit=audit.to_dict(),
        retrieval_citation_jaccard=jac,
        judge=judge_info,
    )


def check_critical_case(
    case: dict[str, Any],
    resp: AgentResponse,
    qrels: dict[str, set[str]] | None = None,
    recall_k: int = 10,
) -> CaseEvaluation:
    """Apply YAML rules: min_recall_at_10, min_citation_verifiable_rate, etc."""
    cid = case["id"]
    rules = case.get("assert", {})
    checks: dict[str, Any] = {}

    if "min_recall_at_10" in rules and qrels is not None:
        rel = qrels.get(resp.query_id, set())
        ordered = [d.doc_id for d in resp.retrieved if d.doc_id]
        recall = retrieval_recall_at_k(ordered, rel, recall_k)
        thr = float(rules["min_recall_at_10"])
        ok = recall >= thr
        checks["min_recall_at_10"] = {"value": recall, "threshold": thr, "ok": ok}

    if "min_summary_length" in rules:
        ok = len(resp.summary) >= int(rules["min_summary_length"])
        checks["min_summary_length"] = ok

    if "max_citation_count" in rules:
        ok = len(resp.citations) <= int(rules["max_citation_count"])
        checks["max_citation_count"] = ok

    if "min_citation_count" in rules:
        ok = len(resp.citations) >= int(rules["min_citation_count"])
        checks["min_citation_count"] = ok

    if "min_citation_verifiable_rate" in rules:
        audit = audit_citations(resp)
        thr = float(rules["min_citation_verifiable_rate"])
        ok = audit.verifiable_rate >= thr
        checks["min_citation_verifiable_rate"] = {"value": audit.verifiable_rate, "threshold": thr, "ok": ok}

    if "citations_subset_of_retrieval" in rules and rules["citations_subset_of_retrieval"]:
        rset = resp.retrieved_doc_ids
        cited = {c.doc_id for c in resp.citations if c.doc_id}
        bad = cited - rset
        ok = len(bad) == 0
        checks["citations_subset_of_retrieval"] = {"ok": ok, "violations": sorted(bad)}

    passed = all(
        v if isinstance(v, bool) else v.get("ok", True)
        for v in checks.values()
    )
    return CaseEvaluation(case_id=cid, passed=passed, checks=checks)


def run_full(
    response_path: Path,
    qrels_path: Path,
    critical_path: Path | None,
    run_judge: bool = False,
) -> dict[str, Any]:
    data = json.loads(response_path.read_text(encoding="utf-8"))
    resp = agent_response_from_json(data)
    qrels = load_qrels(qrels_path)
    report = evaluate_response(resp, qrels, run_judge=run_judge)

    out: dict[str, Any] = {
        "query_id": report.query_id,
        "recall_at_10": report.recall_at_10,
        "citation_audit": report.citation_audit,
        "retrieval_citation_jaccard": report.retrieval_citation_jaccard,
        "judge": report.judge,
        "critical_cases": [],
    }

    if critical_path and critical_path.exists():
        cases = load_critical_cases(critical_path)
        for c in cases:
            if c.get("query_id") != resp.query_id:
                continue
            ev = check_critical_case(c, resp, qrels=qrels)
            out["critical_cases"].append(
                {
                    "id": ev.case_id,
                    "passed": ev.passed,
                    "checks": ev.checks,
                }
            )

    return out


def compare_to_baseline(current: dict[str, Any], baseline: dict[str, Any], tolerances: dict[str, float]) -> dict[str, Any]:
    """
    tolerances e.g. {"recall_at_10": 0.03, "verifiable_rate": 0.02}
    Returns regressions list.
    """
    regressions: list[str] = []
    cur_r = current.get("recall_at_10")
    base_r = baseline.get("recall_at_10")
    if isinstance(cur_r, (int, float)) and isinstance(base_r, (int, float)):
        if cur_r < base_r - tolerances.get("recall_at_10", 0.0):
            regressions.append(f"recall_at_10 dropped: {cur_r} < {base_r - tolerances.get('recall_at_10', 0.0)}")

    cur_v = (current.get("citation_audit") or {}).get("verifiable_rate")
    base_v = (baseline.get("citation_audit") or {}).get("verifiable_rate")
    if isinstance(cur_v, (int, float)) and isinstance(base_v, (int, float)):
        tol = tolerances.get("verifiable_rate", 0.02)
        if cur_v < base_v - tol:
            regressions.append(f"citation verifiable_rate dropped: {cur_v} < {base_v - tol}")

    return {"ok": len(regressions) == 0, "regressions": regressions}
