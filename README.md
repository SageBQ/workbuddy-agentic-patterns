# Agentic Patterns Workflow

把 Anthropic 的八种智能体模式落地为 [WorkBuddy](https://www.workbuddy.cn/) 上可执行的工作流。不是堆砌提示词，而是：面对任意任务，按渐进复杂度选出最小够用的模式组合，用 WorkBuddy 原生能力实现，并用评测证明改动真的有效。

## 核心信条

1. **从单一智能体开始**。只有当前模式确实撑不住时，才加下一层复杂度。
2. **顺序固定的事写进代码/流程**，不让模型每次运行时重新规划路径。
3. **无法度量的改动不值得保留**；永不相信单次运行结果。

## 安装

把本仓库放到 WorkBuddy 的用户级技能目录（跨项目可用）：

```bash
git clone https://github.com/SageBQ/workbuddy-agentic-patterns.git \
  ~/.workbuddy/skills/agentic-patterns-workflow
```

或直接下载解压到 `~/.workbuddy/skills/agentic-patterns-workflow/`。放好后重启一次会话即可加载。

## 使用

直接在对话里描述任务即可触发，例如：

- “帮我设计一个多智能体审稿工作流”
- “这个提示词改动是否真的更好，做个 A/B”
- “要不要给这个任务加并行化”

技能会按决策阶梯选模式、映射到 WorkBuddy 原生机制（Agent / Team / Skill / Task / automation / MCP / hooks / memory），必要时建立评测记账。

## 八种模式

| 模式 | 核心 | WorkBuddy 机制 |
|---|---|---|
| 单一智能体 | 一个模型 + 少量工具，思考→行动→观察 | 主会话 + Skill / 单个 Agent |
| 提示链 | 固定流水线，阶段输出即下阶段输入 | Skill 固定步骤 + Task 分阶段 |
| 路由分发 | 低成本分类器把输入分到专用通道 | 主代理分类 + 不同 Skill / 模型档位 |
| 并行化 | 独立子任务同时执行再汇总/投票 | 同一消息多个 Agent 调用 |
| 编排器 | 规划器动态拆子任务，worker 回摘要 | Team + 多 teammate + SendMessage |
| 评估器-优化器 | 生成→按标准打分→反馈重写，到通过或轮次上限 | 生成 Agent + 评估 Agent 循环 |
| 运行框架 | 少工具、按需上下文、沙箱与钩子 | MCP 配置 + memory + hooks |
| 评测 | 固定测试集上打分，只保留提升版本 | automation + `run_ledger.py` |

评测是横切层，从最简单的模式起就能叠加，不是最后才做。

## 渐进决策阶梯

```
L0 单一智能体 → L1 提示链 → L2 路由 ──► L4 编排器
      │             │                       │
      │             └──► L3 并行化 ◄─────────┘
      └────────► L5 评估器-优化器 ◄──────────┘
                       │
                       ▼
                 L6 运行框架（harness）

L7 评测：横切所有级别，从 L0 起就可叠加
```

每次升级都要有理由：当前模式在哪个具体任务上失效、失败属于哪一类（路径 / 并行 / 分工 / 质量）、额外成本是否值得、有没有评测数据支撑。

## 评测记账工具

`scripts/run_ledger.py`，纯标准库，Python 3.8+：

```bash
python <SKILL>/scripts/run_ledger.py init <PROJECT> --tasks 20
python <SKILL>/scripts/run_ledger.py record <PROJECT> --version v3 \
  --task-id task-04 --score 0.83 --success 1 --tokens 4200 --turns 6
python <SKILL>/scripts/run_ledger.py compare <PROJECT> --base v2 --candidate v3
python <SKILL>/scripts/run_ledger.py report <PROJECT>
python <SKILL>/scripts/run_ledger.py promote <PROJECT> --version v3
```

`compare` 会输出主指标与成本指标的差异，只有主指标提升才判定 KEEP；每个版本运行不足 3 次会警告“单次运行不是证据”。数据落在 `<PROJECT>/eval/ledger.json`，任务清单在 `<PROJECT>/eval/tasks.md`。

## 文件结构

```
.
├── SKILL.md                     技能主入口
├── README.md                    本文件
├── .gitignore
├── references/
│   ├── decision-ladder.md       渐进决策阶梯与升级/降级信号
│   ├── workbuddy-mapping.md     八模式 → WorkBuddy 机制对照与能力边界
│   ├── patterns-catalog.md      八模式完整目录与自检清单
│   ├── prompt-templates.md      可直接改写的提示词模板
│   └── eval-protocol.md         评测集、记账 schema、A/B 门禁
└── scripts/
    └── run_ledger.py            评测记账 CLI
```

## 许可

可自由使用与修改。
