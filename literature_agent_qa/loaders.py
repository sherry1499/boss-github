from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from .protocols import AgentResponse, Citation, RetrievedDoc


def load_qrels(path: Path) -> dict[str, set[str]]:
    """qrels.json: { query_id: [doc_id, ...] }"""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {q: set(ids) for q, ids in data.items()}


def load_critical_cases(path: Path) -> list[dict[str, Any]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return raw.get("cases", [])


def agent_response_from_json(data: dict[str, Any]) -> AgentResponse:
    retr = [
        RetrievedDoc(
            doc_id=d["doc_id"],
            score=d.get("score"),
            title=d.get("title"),
            snippet=d.get("snippet"),
            metadata=d.get("metadata") or {},
        )
        for d in data.get("retrieved", [])
    ]
    cites = [
        Citation(
            ref_id=c.get("ref_id", str(i)),
            doc_id=c.get("doc_id"),
            doi=c.get("doi"),
            url=c.get("url"),
            title=c.get("title"),
        )
        for i, c in enumerate(data.get("citations", []))
    ]
    return AgentResponse(
        query_id=data["query_id"],
        query_text=data["query_text"],
        summary=data.get("summary", ""),
        retrieved=retr,
        citations=cites,
        raw=data,
    )
