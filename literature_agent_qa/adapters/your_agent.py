"""
将此处替换为对真实 Literature Agent 的调用，并映射为 AgentResponse。

示例签名：

    def call_literature_agent(query_text: str, query_id: str) -> AgentResponse:
        ...
"""

from __future__ import annotations

from literature_agent_qa.protocols import AgentResponse


def call_literature_agent(query_text: str, query_id: str) -> AgentResponse:  # noqa: ARG001
    raise NotImplementedError("接入 ASCI Orchestrator 或内部 API 后实现此函数")
