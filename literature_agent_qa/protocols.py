from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RetrievedDoc:
    """Single retrieved chunk or document."""

    doc_id: str
    score: float | None = None
    title: str | None = None
    snippet: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Citation:
    """Structured citation from agent output."""

    ref_id: str
    doc_id: str | None = None
    doi: str | None = None
    url: str | None = None
    title: str | None = None


@dataclass
class AgentResponse:
    """Normalized Literature Agent output for evaluation."""

    query_id: str
    query_text: str
    summary: str
    retrieved: list[RetrievedDoc]
    citations: list[Citation]
    raw: dict[str, Any] | None = None

    @property
    def retrieved_doc_ids(self) -> set[str]:
        return {d.doc_id for d in self.retrieved if d.doc_id}
