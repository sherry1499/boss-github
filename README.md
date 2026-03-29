# Literature Agent 测试方案 DEMO

面向 **ASCI 多智能体架构** 中的 **Literature Agent**（文献检索 → 过滤 → 摘要 → 综述生成，基于 RAG）的可落地测试工程示例。

本仓库不是真实 Agent 实现，而是 **测试设计 + 可执行评估骨架**，便于 fork 后接入你们的 Orchestrator / API。

## 快速开始

```bash
cd literature-agent-qa-demo
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
pytest tests/ -q
python -m literature_agent_qa evaluate --agent-response examples/sample_agent_response.json
```

启用 LLM-as-Judge（需 `OPENAI_API_KEY`，可选 `OPENAI_API_BASE`）：

```bash
python -m literature_agent_qa evaluate --agent-response examples/sample_agent_response.json --judge
```

## 仓库结构

| 路径 | 说明 |
|------|------|
| [docs/TESTING_PLAN.md](docs/TESTING_PLAN.md) | 完整测试方案（七大维度 + 优先级 + 可量化标准） |
| [fixtures/](fixtures/) | 黄金查询、qrels、边界场景、关键用例 YAML |
| [literature_agent_qa/](literature_agent_qa/) | 指标计算、引用校验、LLM-as-Judge 适配层、CLI |
| [examples/](examples/) | 示例 Agent 输出 JSON，用于本地跑通流水线 |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | GitHub Actions：安装依赖 + pytest |

## 接入你们系统

1. 实现 `literature_agent_qa/adapters/your_agent.py` 中 `call_literature_agent(query) -> AgentResponse`（参考 `protocols.py`）。
2. 将 `fixtures/golden_queries.jsonl` 与 `fixtures/qrels.json` 换成真实业务数据。
3. 配置环境变量 `OPENAI_API_BASE` / `OPENAI_API_KEY`（或改 `llm_judge.py` 指向内部判分模型）。

## 许可证

MIT（可按需修改）。
