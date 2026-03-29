from literature_agent_qa.citation_audit import audit_citations
from literature_agent_qa.loaders import agent_response_from_json


def test_audit_verifiable():
    data = {
        "query_id": "q1",
        "query_text": "t",
        "summary": "s",
        "retrieved": [{"doc_id": "d1"}],
        "citations": [{"ref_id": "1", "doc_id": "d1", "doi": "10.1234/zenodo.1234567"}],
    }
    r = audit_citations(agent_response_from_json(data))
    assert r.verifiable_rate == 1.0
