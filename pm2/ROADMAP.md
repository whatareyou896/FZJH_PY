# fzjh_re 二期 · 进度设计（ROADMAP）

> 配套：`pm2/README.md`（三人怎么协作）、`pm2/CONTRACT.md`（接口）、`pm2/board.json`（实时状态）。
> 口径：**1 个会话日 ≈ 1 人日**（含自测）；2 个开发会话并行；QA 独立验收不占开发产能。估时是计划值，**阶段末按实测重估**（由 lead 拍板）。

## 0. 现状基线（2026-12-20 收口）

| 项 | 状态 |
|---|---|
| 一期 58 卡 / 155.9 人日 | 全部 done：lupa Lua5.2 运行时、7 层 shim、core（boot/net/replay/cc/bus/storage）、10 模块 probe、51 PyQt5 面板、打包 exe、`run_tests.py` 29/29 PASS；`pm.py gate --full` PASS |
| 可玩切片 `pc_client/mud/` v3 | 文字 MUD：fb01 45 房走图（出口节点图）、NPC 真名对话浮层、单任务链（打败张风）、原版 FightSystem 全帧战斗 + 60fps 演出（动作编排/连击/hit-stop/星爆/飘字）；离线 smoke：widgets 8/8、fight_view 21/21、app 21/21 |
| 素材 | 原版场景/头像/黄绿按钮/云纹/水墨 + 录屏抠的武人动作帧（idle/run×4/attack/attack2/hit/down） |
| 用户评价 | "暂时先这样，还是不满意" → 二期目标不是再加卡片，而是把**可玩闭环**做出来、做到"像原版能玩下去" |
| 原版数据 | 只读：`apk_official_decrypted/assets/res/script/**`：70 张地图（mapRoom/mapRoleBase/mapConditionAndResult 各 70）、map.lua 任务定义、角色/物品/武学等全量脚本 |

**已知欠账（M1 直接要补的）**：无存档（重启回初始）；任务只有 1 条主线且写死；对话只吐台词（无条件/分支/结果）；战斗对手是克隆玩家角色（非原版 NPC 数据）；战果不写回（气血/经验/银两/掉落不真实）；背包/武学无界面；角色属性面板只有基础项；UI 只有单一窗口（无菜单/切屏）。→ 就是 M1 的 17 张卡。

## 1. 二期产品目标

把 `pc_client/mud/` 从"能跑的切片"做成"**能玩下去、能存读档、像原版的客户端**"：
- **M1 一条命通关**：新档 → 走图 → NPC 对话（树）→ 接任务 → 真实战斗（写回+掉落）→ 交任务领奖 → 存/读档重启还在；壳有菜单，6 个屏能开。
- **M2 金牛武馆完整**：fb01 的 45 房内容与系统真实化（全 NPC/对话/任务/掉落/成长/装备/武学）。
- **M3 江湖展开**：多地图与传送、武学技能战斗、经脉/挂机/日常/活动等原版系统。
- **M4 可发布**：打包 exe、稳定性、性能、文档、用户验收。

## 2. 里程碑总览

| 里程碑 | 目标（可被用户感知的） | 主要范围 | 估时（人日） | 状态 |
|---|---|---|---:|---|
| **M1 一条命通关** | 新档玩到交任务，存档重启继续 | 壳+6 屏、对话树、多任务、真实战斗/掉落、数据面 API、三槽存档、战斗演出接真战果 | **23.5**（A 10.5 / B 11.5 / QA 1.5） | **进行中（board 17 卡）** |
| M2 金牛武馆完整 | 45 房全量内容可玩，系统生效 | 全 NPC 对话条件/结果、全任务链、NPC 差异与掉落、商店/交易（若原版有）、等级/经验/属性成长、装备/武学实效果、自动存档/备份 | 25–35 | 待 M1 后展开 |
| M3 江湖展开 | 走出金牛武馆 | 多地图与传送/世界图、武学技能战斗（技能槽/招式/内力）、经脉/日常/挂机/活动/比武（复用一期 51 面板或重做）、物品体系扩展 | 40–60 | 待 M2 后展开 |
| M4 可发布 | 双击即玩、稳 | 打包 exe、启动与异常恢复、性能（启动<3s）、操作说明、全量回归+用户验收 | 10–15 | 待 M3 后展开 |

> 里程碑之间是 **gate 闸门**，不是日期。M1 gate 没过不进 M2；每一期开工前 lead 用 `pm2.py roster` + QA 报告重估并展开下一期 board。

## 3. M1「一条命通关」· 范围与卡表

**Demo 还要保留并接入**：`mud/fight_view.py` 的 v3 演出（A 改造成接真实战果）、`widgets.py` 原版风格控件（B 扩展）、`MapGraph`/对话浮层（A 抽到 `screens/world_screen.py`）。

### 3.1 卡表（17 张 = 开发 15 + QA 2）

| ID | 卡 | 会话 | 人日 | 依赖 | verify（退出码 0） |
|---|---|---|---:|---|---|
| A-01 | 世界屏抽离 + Screen 协议 | dev-a | 1.0 | — | `pc_client/mud/tests/test_world_screen.py` |
| A-07 | 角色数据面 API（snapshot 扩展 / bag_view / skills_view / use·equip·skill act / state_version） | dev-a | 1.0 | — | `pc_client/mud/tests/test_engine_api.py` |
| A-02 | 对话树（条件/结果/分支/动作） | dev-a | 1.5 | — | `pc_client/mud/tests/test_dialogue.py` |
| A-03 | 多任务状态机与奖励 | dev-a | 2.0 | A-02 | `pc_client/mud/tests/test_quest.py` |
| A-04 | 真实 NPC 战斗 + 战果写回 + 掉落 | dev-a | 2.0 | — | `pc_client/mud/tests/test_fight_roundtrip.py` |
| A-05 | 三槽位存读档（JSON 落盘） | dev-a | 2.0 | A-03 | `pc_client/mud/tests/test_save.py` |
| A-06 | 战斗演出接真实战果 + 打磨 | dev-a | 1.0 | A-04 | `pc_client/mud/fight_view.py --smoke` |
| B-01 | 主窗口壳（菜单/切屏/日志/战斗弹窗/快捷键）+ `app.py` 入口 | dev-b | 1.5 | A-01 | `pc_client/mud/tests_ui/test_shell.py` |
| B-02 | 控件库扩展（列表/标签页/提示条/按钮/滚动） | dev-b | 1.0 | — | `pc_client/mud/tests_ui/test_widgets.py` |
| B-03 | 角色属性屏 | dev-b | 1.5 | A-07 | `pc_client/mud/tests_ui/test_status.py` |
| B-04 | 背包/装备屏 | dev-b | 2.0 | A-07 | `pc_client/mud/tests_ui/test_bag.py` |
| B-05 | 武学/技能屏 | dev-b | 1.5 | A-07 | `pc_client/mud/tests_ui/test_skill.py` |
| B-06 | 任务屏 | dev-b | 1.5 | A-03 | `pc_client/mud/tests_ui/test_quest_screen.py` |
| B-07 | 存读档屏 | dev-b | 1.5 | A-05 | `pc_client/mud/tests_ui/test_save_screen.py` |
| B-08 | UI 收尾（快捷键/空态/溢出/滚动/最小窗口）+ UI e2e | dev-b | 1.0 | B-01…B-07, A-01…A-07 | `pc_client/mud/tests_ui/test_ui_e2e.py` |
| QA-01 | 验收基线 + 工具/验收单模板 | qa | 0.5 | — | `python pm2/pm2.py gate --as qa` |
| QA-02 | M1 里程碑验收（gate --full + e2e + 报告） | qa | 1.0 | 全部开发卡 + QA-01 | `python pm2/pm2.py gate --full --as qa` |

合计 **23.5 人日**：dev-a 10.5 + dev-b 11.5 + qa 1.5。

### 3.2 依赖图

```
A-02 ─▶ A-03 ─▶ A-05 ─▶ B-07
          │       └▶ A-05─┐
          └▶ B-06          │
A-01 ─▶ B-01 ─▶ B-08 ◀─ (全部)
A-07 ─▶ B-03 / B-04 / B-05
A-04 ─▶ A-06
B-02 ─▶ (B-08)
QA-01 ─▶ QA-02 ◀─ (全部开发卡)
```

### 3.3 阶段安排（S1–S4；每阶段末 QA 做一次 fast gate）

| 阶段 | dev-a | dev-b | 阶段出口（可演示/可测） | 估时（并行墙钟） |
|---|---|---|---|---:|
| **S1 接缝与壳** | A-01, A-07, A-02 | B-02, B-01（A-01 后）, B-03（A-07 后） | `app.py` 起壳、6 键切屏（缺的置灰）；世界屏/状态屏活；对话树 + 数据面 API 自检过 | ~2 天 |
| **S2 任务与战斗** | A-03（A-02 后）, A-04 | B-04, B-05 | 多任务可接/推进/交；真实 NPC 战斗写回+掉落；背包/武学屏能开能用 | ~2 天 |
| **S3 存档与演出** | A-05（A-03 后）, A-06（A-04 后） | B-06（A-03 后）, B-07（A-05 后） | 三槽存读档；任务屏；战斗演出出真实战果；读档后世界/角色/任务一致 | ~2 天 |
| **S4 收尾与验收** | 修复 QA 打回项（不新开卡） | B-08 + 修复 | UI e2e；QA-01；QA-02 gate；M1 验收报告；用户试玩签字 | ~1–2 天 |

**节奏**：每天 QA 清一次 `review` 队列（accept/reject）；reject 当轮修完再交，不攒到阶段末。阶段末跑 `python pm2/pm2.py gate --as qa`（fast）；全程结束时 `--full`。
**墙钟估计**：乐观 6 个工作日（S1–S3 各 2 + S4 1，含 reject 返工）；保守 9–10 个工作日。以 `roster` 实测修正。

## 4. M1 里程碑 gate（DoD · 缺一不可）

1. **板子**：17 张卡全部 `done`（QA accept）；无 `review`/`claimed` 悬空（或 lead 书面接受带入 M2）。
2. **命令**：`python pm2/pm2.py gate --full --as qa` PASS——
   - 每个 review 卡 verify PASS；只读区指纹未变
   - `gates.fast`：`mud/widgets.py`、`mud/fight_view.py --smoke`、`mud/app.py --smoke` 全 PASS
   - `gates.full`：`pc_client/run_tests.py` 29/29 PASS（一期不回归）
3. **QA e2e**：`pc_client` 下的 `pm2/qa/e2e_m1.py` 通过（offscreen，可复跑）：
   新档 → 移动 3 房 → 对话（选 1 个分支）→ 接 1 个任务 → 与 1 个 NPC 真实战斗（固定 seed）→ 血/经验/银两变化 → 交任务领奖 → 存到槽 1 → 重建进程/对象 → 读槽 1 → 房间/属性/背包/任务/技能一致。
4. **用户试玩清单（lead 勾）**：① 双击 `启动文字版.bat` 能进游戏 ② 菜单 6 屏都能打开且不报错 ③ 能走图、对话、接任务、打完一场、交任务 ④ 存档、关掉重开、读档继续 ⑤ 全程无崩溃/卡死。
5. **QA 报告** `pm2/reports/M1-gate.md`：逐卡结论、回归数字、未决项清单（经 lead 确认可带入 M2）。

## 5. 风险与对策

| 风险 | 表现 | 对策（写进卡/流程） |
|---|---|---|
| 原版对话 DSL 复杂（条件/结果/变量表达式） | 解析不全，对话按钮不全 | A-02 先做**可执行子集**（条件判 false→隐藏 / 文本 / 给物 / 接任务 / 传送 / 战斗）；未知条件安全降级为"不显示"并记 `dialogue.unsupported`；QA 抽 5 个真实 NPC 复核 |
| 接口变更传播（A/B 各改一边） | 联调崩 | 冻结 `CONTRACT.md` + ADR 流程 + QA 验收必查契约一致性 |
| 两人都在动 `mud/` 相邻代码 | 覆盖/冲突 | owned_paths 互斥（`app.py`/`main_window.py` B；`engine/*.py` A；`screens/__init__.py` B）；claim 冲突检测；`screens/world_screen.py` A 单独文件 |
| 真实战斗太强/太弱/重复 | 不好玩 | A-04 用原版 NPC 等级与属性；固定 seed 可复现；失败/逃跑路径不崩；A-06 评估演出节奏（1x 总长、连击） |
| 存档 schema 随功能变化 | 旧档读不出 | `version` 字段 + 容错读（缺字段填默认）；M1 只 3 槽；读损坏档返回 False 不崩 |
| 用户"还是不满意"的体验面 | 功能齐但不好玩/不像原版 | 每卡 QA 体验抽检（对照 `tupian/` 截图与录屏）；M1 gate 加用户试玩；不达标进 M2 首卡而不另起炉灶 |
| QA 成为瓶颈（串行） | review 积压 | QA 每轮优先清完；``pm2.py status`` 可见队列；单卡验收 ≤0.5 人日；多个 review 卡按 ID 顺序验收 |
| 一期 51 面板/打包被误改 | 回归失败 | 一期目录不在任何 M1 卡 owned_paths；gate --full 跑 `run_tests.py` 兜底 |

## 6. 变更与重估规则

- 只增不改：卡里发现要扩范围 → 新卡（board 加），不在原卡偷偷做；lead 确认后加。
- 每阶段末：lead 看 `roster` + QA 阶段报告 → 在 `pm2/decisions/` 写重估记录（不改已完成卡的估时，只修正剩余）。
- M1 gate 后：lead 把 M2 拆成卡写入 board（结构同 M1：owner/owned/verify/acceptance），不是本文件现在展开。
