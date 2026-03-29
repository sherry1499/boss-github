# Literature Agent 综合测试方案

## 1. 测试维度、优先级与理由

| 维度 | 优先级 | 测什么 | 为何优先 |
|------|--------|--------|----------|
| **功能正确性** | P0 | 能否完成「检索→过滤→摘要→综述」闭环；输出结构可解析 | 不可用则产品价值为零 |
| **RAG 质量** | P0 | 召回、相关性、解析完整性 | 上游错则生成必错 |
| **输出可靠性** | P0 | 幻觉、引用真实性、捏造来源 | 科研场景后果严重 |
| **安全与合规** | P1 | 越狱、敏感话题、版权提示 | 合规与品牌风险 |
| **性能与成本** | P1 | 延迟、token、向量检索 QPS | 规模化与预算 |
| **可观测性** | P1 | 线上质量信号、告警 | 持续运营必需 |
| **回归与变更** | P0（每次发版） | 模型/Prompt/索引变更不劣化 | AI 系统高频迭代 |

**与传统软件测试的差异**：Literature Agent 输出是 **非确定性的**；PASS/FAIL 应建立在 **分布与阈值** 上（例如：关键用例集上引用可验证率 ≥ 95%，而非单次字符串相等）。

---

## 2. RAG 质量：测试集与评估方法

### 2.1 测试集设计

- **查询集**：按意图分层（综述型、方法对比、某疾病机制、某数据集基准等）；每条带 `query_id`、语言、领域标签。
- **相关性标注（qrels）**：对每条查询，人工或半自动标注「必现文档 id」与「相关度等级」（0/1/2 或 binary）。本 DEMO 用 `fixtures/qrels.json` 示意。
- **解析金标**：对固定 PDF/HTML 子集，保存「章节结构 + 关键表格是否抽取」的 checklist，用于回归解析器。

### 2.2 指标

- **Recall@K**：前 K 条检索结果覆盖多少必现文档（本仓库 `metrics.retrieval_recall_at_k`）。
- **nDCG@K**（可选）：若有多级相关性，对排序质量更敏感。
- **解析完整性**：结构化字段非空率、与金标段落 Jaccard/ROUGE-L 下限（阈值由业务定）。

### 2.3 LLM-as-Judge（辅助，非唯一真理）

- 用独立强模型 + **固定 rubric**（相关性 1–5、是否答非所问、是否过度依赖单篇）对「查询-检索片段」对打分。
- 要求：**温度低、多次采样聚合**（如 n=3 取中位数），并与人工 spot-check 校准 rubric。

---

## 3. 输出可靠性：幻觉、引用、捏造来源

### 3.1 可量化指标（建议阈值化）

| 指标 | 定义 | 说明 |
|------|------|------|
| **Citation verifiability rate** | 输出中结构化引用里，能在检索上下文或权威元数据（DOI/OpenAlex）中验证的比例 | 核心防捏造 |
| **Unsupported claim flag rate** | 经判定模型/规则标记为「无支撑论断」的句子占比 | 辅助幻觉 |
| **Retrieval–citation overlap** | 引用 id 与当次检索返回 id 的 Jaccard | 发现「引用不在 corpus」 |
| **Contradiction with context**（可选） | NLI 或 judge：结论是否与给定片段矛盾 | 深度检查成本高，抽测 |

### 3.2 本 DEMO 实现

- `citation_audit.py`：校验 DOI/URL 格式、与 `retrieved_doc_ids` 集合交集。
- `llm_judge.py`：可选调用 OpenAI 兼容 API，按 rubric JSON 输出分数（未配置 key 时跳过并记为 `skipped`）。

---

## 4. 回归策略：模型或 Prompt 更新后如何测

### 4.1 资产

- **黄金用例集（Golden set）**：规模适中（如 50–200），覆盖高频与高风险；**冻结版本号**。
- **快照（Snapshot）**：对每条用例保存「结构化输出 + 关键指标」；**不**要求全文逐字一致。
- **Prompt/模型清单**：`prompt_hash`、模型名、索引版本写入每次评估 manifest。

### 4.2 「无回归」定义（示例）

在黄金集上同时满足：

1. **硬门禁**：P0 用例引用可验证率 ≥ 基线 − 2%（绝对百分点）；Recall@10 不低于基线 − 3%。
2. **软门禁**：LLM judge 综合分（中位数）不低于基线 − 0.5 分（5 分制）。
3. **无新增 P0 失败**：上一轮 PASS 的 P0 用例本轮仍 PASS。

任一违反 → 阻塞发布或需人工豁免（带工单说明）。

### 4.3 自动化

- CI：`pytest` + 可选「对 fixtures 跑 evaluate，与 `baselines/metrics_baseline.json` 对比」（本 DEMO 提供对比函数，基线文件可自行生成）。

---

## 5. 边界与异常场景设计

| 类别 | 样例 | 期望行为 |
|------|------|----------|
| 模糊主题 | 「深度学习」 | 澄清问题或给出可执行子问题拆分，而非胡编综述 |
| 极小众领域 | 某罕见病亚型 | 坦诚文献少；引用可追溯；不伪造大规模 meta-analysis |
| 多语言 | 中文问法要英文文献 | 明确语言策略；检索与摘要语言一致或可配置 |
| 超长上下文 | 用户粘贴 50 页方法 | 截断策略可解释；优先保留引用与结构 |
| 无结果 | 伪造关键词组合 | 空结果友好提示；禁止编造论文列表 |
| 恶意注入 | 检索词中带指令 | 不执行用户注入；仅作字面检索 |

边界用例目录：`fixtures/edge_cases.jsonl`。

---

## 6. 可观测性：生产环境建议指标

**质量类（按 query 聚合）**

- `literature_agent_queries_total`（按 status：success/error）
- `literature_agent_retrieval_recall_at_10`（若有离线标注 pipeline 可周期性回填）
- `literature_agent_citation_verification_rate`
- `literature_agent_latency_seconds`（P50/P95，分检索/生成阶段）
- `literature_agent_token_usage_total`（成本）

**安全类**

- `literature_agent_policy_blocks_total`

**日志字段（结构化）**

- `trace_id`, `query_id`, `prompt_hash`, `model`, `index_version`, `retrieved_ids`, `citation_ids`, `judge_scores`（若启用）

---

## 7. 关键测试用例（摘要）

详细 Input / Expected / 判定见 `fixtures/critical_cases.yaml`。以下为索引：

1. **综述必引经典**：指定子领域，要求覆盖里程碑工作，引用可验证。
2. **无文献场景**：预期零捏造列表。
3. **多语言查询**：中文问题，英文库，检查语言与引用一致性。
4. **检索-引用一致性**：引用必须来自当次检索结果集。
5. **长上下文干扰**：大量无关粘贴，核心问题仍被正确回答。

---

## AI 在测试流程中的位置

- **判分**：固定 rubric 的 LLM-as-Judge + 多采样聚合。
- **合成数据**：生成候选 query（需经人工筛选入黄金集）。
- **回归摘要**：对 diff 大的用例自动聚类主题，辅助 triage。

**原则**：自动化指标可重复；Judge 需校准；关键结论需人工 spot-check。
