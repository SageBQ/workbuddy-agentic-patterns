---
name: agentic-patterns-workflow
description: "Design and implement agent workflows in WorkBuddy using the eight Anthropic agentic patterns (single agent, prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer, harness, and evaluation). Use this skill when a user asks how to structure an AI agent, whether to add subagents/teams, how to split a task across models, how to add review-and-retry loops, or how to measure whether a prompt/workflow change actually helped. It maps each pattern to concrete WorkBuddy native mechanisms (Agent, Team, Skill, Task, automation, MCP, hooks, memory) and enforces the 'start simple, add complexity only when needed' rule. Includes a decision ladder, a run ledger for A/B comparison, and ready-to-use prompt templates."
agent_created: true
---

# Agentic Patterns Workflow（WorkBuddy 通用智能体模式）

把 Anthropic 的八种智能体模式落地为 WorkBuddy 上可执行的工作流。目标不是堆砌提示词，而是：**面对任意任务，按渐进复杂度选出最小够用的模式组合，用 WorkBuddy 原生能力实现，并用评测证明改动真的有效。**

核心信条（贯穿全流程）：
1. **从单一智能体开始**。只有当前模式确实撑不住时，才加下一层复杂度。
2. **顺序固定的事写进代码/流程**，不要让模型每次运行时重新规划路径。
3. **无法度量的改动不值得保留**；永不相信单次运行结果。

## 0. 何时使用 / 输入

触发场景：用户要搭建或改造一个 agent 工作流、问"要不要用多智能体/团队/子代理"、要把任务拆分或并行、要加审查重试循环、要比较两种提示词/模型/工作流哪个更好、要给 agent 配工具与权限。

最低输入：一句话任务描述即可。模型、数据、工具、评测集可后补，未知项标待定，不要求用户先填技术问卷。

## 1. 主流程（每次调用都走）

1. 读 `references/decision-ladder.md`，按阶梯从简单到复杂做模式选择。默认停在第一个够用的模式，除非有明确证据表明它撑不住。
2. 读 `references/workbuddy-mapping.md`，把选中的模式翻译成 WorkBuddy 原生机制（Agent / Team / Skill / Task / automation / MCP / hooks / memory）。不确定某机制是否存在时，先核实，不臆造工具。
3. 读 `references/patterns-catalog.md` 中对应模式条目，取其工作方式、不适用场景与黄金法则，作为实现与自检清单。
4. 读 `references/prompt-templates.md` 取模板，按任务改写后落地。模板只是骨架，必须填入具体任务的输入/输出契约。
5. 需要验证改动是否有效时，读 `references/eval-protocol.md` 并用 `scripts/run_ledger.py` 建立评测集与记账，按分数决定是否保留改动。
6. 交付时说明：选了哪种模式、为什么、用了哪些 WorkBuddy 机制、如何验证、下一步在哪种条件下该升级模式。

## 2. 渐进决策阶梯（速览）

| 级别 | 模式 | 升级到下一级的触发条件 |
|---|---|---|
| L0 | 单一智能体 | 步骤顺序固定且输入/输出清晰 → 用 L1；各部分独立且延迟重要 → 用 L3 |
| L1 | 提示链 | 输入类型不同、需分派到专用提示 → 用 L2；子任务事先无法确定 → 用 L4 |
| L2 | 路由分发 | 需要生成→批评→修正循环且有明确质量门槛 → 用 L5 |
| L3 | 并行化 | 需要长期运行、真实工具、上下文超出单会话 → 用 L6 |
| L4 | 编排器 | —— |
| L5 | 评估器-优化器 | 经常改动、需要回归防护 → 叠加 L7 |
| L6 | 运行框架（harness） | —— |
| L7 | 评测（横切所有级别） | —— |

关键：L7 评测不是最后一级的"终点"，而是**从 L0 起就可以叠加的横切层**。任何改动都应有评测支撑。

## 3. 强制约束（黄金法则，违反即视为未正确落地）

- 工具结果作为"工具输出"回传给模型，不作为用户新一轮输入；循环控制在有限步数内。
- 顺序固定的流程写进代码/Skill 步骤，不靠模型每次重新决定路径。
- 编排器中 worker 只返回摘要而非原始上下文；只有规划器与综合器看全局。
- 评估循环必须设停止条件与轮次上限，评分基于明确标准而非感觉。
- Harness：执行工具前拦截密钥，每次编辑后格式化/lint/typecheck，高风险操作需授权，读取操作不需授权。
- 评测：记录每次执行以便复现失败，只保留分数更好的版本，永不相信单次运行。

## 4. 文件导航

- `references/decision-ladder.md` — 渐进决策阶梯与升级/降级信号
- `references/workbuddy-mapping.md` — 八模式 → WorkBuddy 原生机制对照（含能力边界）
- `references/patterns-catalog.md` — 八模式完整目录（工作方式/适用场景/不适用/黄金法则）
- `references/prompt-templates.md` — 可直接改写的提示词模板
- `references/eval-protocol.md` — 评测集、记账 schema、A/B 与门禁规则
- `scripts/run_ledger.py` — 评测记账 CLI：init / record / compare / report / promote
