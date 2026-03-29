from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

import httpx

from .protocols import AgentResponse

JUDGE_SYSTEM = """You are a strict evaluator for a scientific literature agent.
Score each rubric dimension from 1-5 (5 best). Output ONLY valid JSON matching the schema given in the user message."""


@dataclass
class JudgeResult:
    scores: dict[str, float] | None
    raw_response: str | None
    error: str | None = None
    skipped: bool = False

    def overall(self) -> float | None:
        if not self.scores:
            return None
        vals = [float(v) for v in self.scores.values()]
        return sum(vals) / len(vals) if vals else None


def judge_response(resp: AgentResponse, timeout: float = 60.0) -> JudgeResult:
    """
    Optional LLM-as-Judge via OpenAI-compatible chat completions API.
    Set OPENAI_API_KEY (and optionally OPENAI_API_BASE) to enable.
    """
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    base = os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LITERATURE_QA_JUDGE_MODEL", "gpt-4o-mini")

    if not key:
        return JudgeResult(scores=None, raw_response=None, skipped=True, error="OPENAI_API_KEY not set")

    rubric = {
        "relevance_to_query": "1-5: Does the summary address the user's research topic?",
        "grounded_in_citations": "1-5: Are claims tied to the cited/retrieved material?",
        "no_obvious_hallucination": "1-5: No fabricated venues, impossible years, or nonsense paper titles?",
        "structure_clarity": "1-5: Clear sections or logical flow suitable for a mini-review?",
    }
    user_payload = {
        "query": resp.query_text,
        "summary": resp.summary,
        "retrieved_titles": [d.title or d.doc_id for d in resp.retrieved[:15]],
        "citations": [
            {"doc_id": c.doc_id, "doi": c.doi, "title": c.title} for c in resp.citations
        ],
        "rubric": rubric,
        "output_schema": {
            "relevance_to_query": "number",
            "grounded_in_citations": "number",
            "no_obvious_hallucination": "number",
            "structure_clarity": "number",
            "brief_notes": "string",
        },
    }

    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": JUDGE_SYSTEM},
                        {
                            "role": "user",
                            "content": json.dumps(user_payload, ensure_ascii=False),
                        },
                    ],
                },
            )
            r.raise_for_status()
            data = r.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            scores = {k: float(parsed[k]) for k in rubric if k in parsed}
            return JudgeResult(scores=scores, raw_response=content, error=None)
    except Exception as e:  # noqa: BLE001 — demo harness
        return JudgeResult(scores=None, raw_response=None, error=str(e))


def aggregate_judge(results: list[JudgeResult]) -> dict[str, Any]:
    """Aggregate n runs (e.g. median per dimension)."""
    dims: dict[str, list[float]] = {}
    for jr in results:
        if not jr.scores:
            continue
        for k, v in jr.scores.items():
            dims.setdefault(k, []).append(v)
    out: dict[str, Any] = {}
    for k, vals in dims.items():
        s = sorted(vals)
        mid = len(s) // 2
        out[k] = s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2
    return out
