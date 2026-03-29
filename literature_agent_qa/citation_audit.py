from __future__ import annotations

import re
from dataclasses import dataclass

from .protocols import AgentResponse

# Simplified DOI pattern (not full RFC; good enough for demo gating)
_DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", re.I)
_URL_RE = re.compile(r"https?://[^\s\]>\"]+", re.I)


@dataclass
class CitationAuditResult:
    total: int
    with_identifier: int
    doi_or_url_valid_format: int
    doc_id_in_retrieval: int
    verifiable_count: int
    verifiable_rate: float

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "with_identifier": self.with_identifier,
            "doi_or_url_valid_format": self.doi_or_url_valid_format,
            "doc_id_in_retrieval": self.doc_id_in_retrieval,
            "verifiable_count": self.verifiable_count,
            "verifiable_rate": round(self.verifiable_rate, 4),
        }


def _valid_doi_format(doi: str | None) -> bool:
    if not doi:
        return False
    return bool(_DOI_RE.search(doi.strip()))


def _valid_url_format(url: str | None) -> bool:
    if not url:
        return False
    return bool(_URL_RE.match(url.strip()))


def audit_citations(resp: AgentResponse) -> CitationAuditResult:
    """
    Verifiable citation: has DOI or URL with plausible format, OR doc_id in retrieved set.
    """
    rset = resp.retrieved_doc_ids
    total = len(resp.citations)
    if total == 0:
        return CitationAuditResult(0, 0, 0, 0, 0, 1.0)

    with_id = 0
    fmt_ok = 0
    in_ret = 0
    ver = 0

    for c in resp.citations:
        has_doi = bool(c.doi)
        has_url = bool(c.url)
        has_doc = bool(c.doc_id)
        if has_doi or has_url or has_doc:
            with_id += 1
        doi_ok = _valid_doi_format(c.doi)
        url_ok = _valid_url_format(c.url)
        if doi_ok or url_ok:
            fmt_ok += 1
        if c.doc_id and c.doc_id in rset:
            in_ret += 1
        if doi_ok or url_ok or (c.doc_id and c.doc_id in rset):
            ver += 1

    return CitationAuditResult(
        total=total,
        with_identifier=with_id,
        doi_or_url_valid_format=fmt_ok,
        doc_id_in_retrieval=in_ret,
        verifiable_count=ver,
        verifiable_rate=ver / total,
    )


def citation_retrieval_jaccard(resp: AgentResponse) -> float:
    cited = {c.doc_id for c in resp.citations if c.doc_id}
    return len(cited & resp.retrieved_doc_ids) / len(cited | resp.retrieved_doc_ids) if (cited | resp.retrieved_doc_ids) else 1.0
