# ADR-0001 · 项目管理框架：文件式看板 + 单一工具 pm.py

- 日期: 2026-12-19
- 状态: 接受
- 决策人: 总头（lead）

## 背景
项目要拆给 6–8 个 agent 异步执行（27 张任务卡 / 145 人日）。本机不是 git 仓库；agent 之间不共享记忆，只能靠文件沟通；
用户（总头）需要随时知道「谁在做什么 / 卡在哪 / 哪些能验收 / 有没有越界」。

## 选项
| 选项 | 好处 | 代价 |
|---|---|---|
| A. GitHub Issues / 云表格 | 多人界面、看板视图 | 需要账号与网络；agent 读写链路长；本机无 git 仓库 |
| B. 纯 Markdown 看板（手工维护） | 零依赖 | 状态靠人记，易漂移；无越界检测、无验收回放 |
| C. **文件式看板 + 单一 CLI（pm.py）** | 所有状态落成 JSON/MD，agent 一条命令即可读写；自动化门禁（verify/scope/只读指纹）；纯标准库离线可用 | 需要遵守 CLI 流程；UI 朴素（终端表格） |

## 决定
选 **C**。`pm/board.json` 是唯一状态源；`pm/tasks/<ID>.md` 是 agent 读的任务卡；`pm.py` 一个入口做 claim/submit/accept/gate/daily；
越界与只读区改动由提交时差异扫描拦住。放弃 A（链路重、本机无 git）；放弃 B（不能自动挡越界）。

## 后果
- 正面：零依赖可离线跑；每个 agent 只需「读卡 → claim → 干活 → 写进度卡 → submit」五步；总头每天一条 `daily` 就有全局。
- 负面 / 后续：
  - 无版本历史 —— 建议后续 `git init` 只追踪 `pc_client/` `pm/` `reports/`（见 risks.md R10）。
  - 路径重叠是启发式（样本路径试探 + --force 兜底），不是数学完备。
  - 若以后多人协作，`board.json` 可直接映射到 Issues（id→标题、state→列、owner→assignee），不需重设计。
