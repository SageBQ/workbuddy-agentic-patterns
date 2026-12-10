# 评测协议（L7 横切层）

无法改进无法度量的东西。评测不是流程末尾的点缀，而是从 L0 起就该叠加的横切层。

## 1. 建立评测集

一个固定小型评测集，三条要求：
1. **真实任务**：来自真实使用场景，不是为方便而造的玩具题。
2. **已知正确答案**：每个任务有可判定的期望输出或判定标准。
3. **固定不变**：评测集一旦建立就冻结；改动评测集要单独记账，否则分数不可比。

规模：起步 5–20 个任务即可，覆盖正常、边界、失败三类。宁可小而真实，不要大而虚假。

## 2. 记账 schema

每次运行记录一条 JSON：

```json
{
  "id": "run-0007",
  "version": "v3",
  "task_id": "task-04",
  "timestamp": "2026-12-10T19:30:00+08:00",
  "metrics": {
    "success": true,
    "score": 0.83,
    "tokens": 4200,
    "turns": 6
  },
  "notes": "改了路由分类提示"
}
```

指标分层：
- **主指标**：成功率或质量分（决定是否保留改动）。
- **成本指标**：token 消耗、轮次数（同等质量下选更省的）。
- **稳定性**：同一版本多次运行的方差；永不相信单次运行。

## 3. A/B 比较与门禁

流程：
1. 在**修改前**跑一遍评测集，记为基线版本。
2. 实施改动。
3. 在**修改后**跑同一评测集，记为新版本。
4. 用 `run_ledger.py compare` 比较两版本。
5. **只有主指标提升才保留改动**；持平或下降则回滚并记录原因。
6. 每个版本至少运行 3 次，取均值与方差，避免单次偶然。

## 4. 用 run_ledger.py

脚本路径：`<SKILL>/scripts/run_ledger.py`（纯标准库，Python 3.8+）。

```bash
# 初始化账本与评测集目录
python <SKILL>/scripts/run_ledger.py init <PROJECT> --tasks 20

# 记录一次运行
python <SKILL>/scripts/run_ledger.py record <PROJECT> \
  --version v3 --task-id task-04 --score 0.83 \
  --success true --tokens 4200 --turns 6 --notes "改了路由提示"

# 比较两个版本（输出主指标/成本指标差异与建议）
python <SKILL>/scripts/run_ledger.py compare <PROJECT> --base v2 --candidate v3

# 生成报告（每版本聚合，含运行次数与方差）
python <SKILL>/scripts/run_ledger.py report <PROJECT>

# 若确认候选版本胜出，标记胜出版本
python <SKILL>/scripts/run_ledger.py promote <PROJECT> --version v3
```

数据落在 `<PROJECT>/eval/ledger.json`，评测任务清单落在 `<PROJECT>/eval/tasks.md`。所有命令只读写这两个文件，不碰其他项目数据。

## 5. 回归门禁

系统已在生产环境或经常发布改动时：
- 把评测接入 CI 或 `automation_update` 定时运行。
- 设定最低分数阈值，低于阈值即阻止发布（回归门禁）。
- 记录每次执行以便复现失败；保留得分更好的方案，丢弃其余。
