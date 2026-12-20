# UI-05 · 长尾界面拆卡方案（20-12-20 草案，待总头确认后建卡）

> 原始 UI-05：30 人日、可选、`--panels all` 一条 verify、`owned_paths = pc_client/ui/panels/**` 整目录 → 单写者，无法并行。
> 拆分原则：**一屏一文件、一卡一组一探针**；子卡 owned_paths 精确到文件（含各自的 `lt_*.py` 探针），
> **互不重叠可并行**；`panels/__init__.py` 与 `probes/ui/run.py --panels all` 只由聚合卡 UI-05Z 统一改。

## 0. 前置与门禁

- [ ] **先等 INT-05 验收**（INT-05 目前 claimed，owned `pc_client/probes/**`；子卡探针放 `probes/ui/lt_*.py` 与它重叠）。
- [ ] **M3 里程碑宣布后**再 `unblock` 各子卡（拆卡时子卡 `blocked = 等 M3`，`depends_on = [INT-05]`；Z 卡 `depends_on = A..H`）。
- [ ] 公共约定：复用 UI-01 widgets / `asset_icon.py`（消费 `pc_client/assets/index.json`，无资源纯文本降级）；**不做动效**；每屏一个文件 `pc_client/ui/panels/<name>.py`、>60 行数据/信号分离；每卡一个独立 offscreen 探针 `pc_client/probes/ui/lt_<组>.py`（`QT_QPA_PLATFORM=offscreen`，BootRuntime 装配 + 原版模型真实调用，grep 只能 `[辅助]`）；不碰 `panels/__init__.py`、`run.py`、`run_tests.py`、`shims/`。
- [ ] 屏幕命名冲突检查：现有 panels 已占 `login/hud/attr/bag/skill/meridian/task/map/store/activity/settings/mail/common_dialog/asset_icon`；新屏一律用下列文件名，禁止复用。

## 1. 拆卡总表（8 组 + 1 聚合 = 30.0 人日）

| 子卡 | 组名 | 屏幕（panel 文件） | 探针 `lt_*.py` | 人日 | 依赖模型（均已 headless 验收） | 优先级 |
|---|---|---|---|---|---|---|
| **UI-05A** | 武学养成 | `shenbing_panel.py`（神兵 84 特效/装备）、`self_created_panel.py`（自创武学）、`fistfoot_panel.py`（拳脚天赋）、`practice_panel.py`（练功/打坐/领悟入口） | `lt_a_cultivation.py` | 5.0 | MOD-03 | P1 |
| **UI-05B** | 家园生活 | `homeland_panel.py`（地皮/家具/仆人/门客 tab）、`house_skin_panel.py`（装修/皮肤）、`homeland_life_panel.py`（生活产出/派遣） | `lt_b_homeland.py` | 3.5 | MOD-07 | P1 |
| **UI-05C** | 比武 PVP | `biwu_panel.py`（上台/挑战/领奖）、`lunjian_panel.py`（论剑）、`pvp_match_panel.py`（匹配/战报） | `lt_c_pvp.py` | 3.0 | MOD-08/06 | P1 |
| **UI-05D** | 挑战·梦境·传承·师门·科举 | `challenge_map_panel.py`（挑战图 86 房）、`dream_panel.py`（梦境层数/奖励）、`inherit_panel.py`（传承 nextRole）、`teacher_build_panel.py`（师门建设）、`exam_panel.py`（科举） | `lt_d_challenge.py` | 4.5 | MOD-10/04 | P1 |
| **UI-05E** | 图鉴·棋牌小游戏 | `tujian_panel.py`（图鉴/成就）、`chessboard_panel.py`（象棋）、`gambling_panel.py`（赌坊）、`minigame_panel.py`（小游戏入口） | `lt_e_collection.py` | 3.5 | MOD-10 杂项/可 require | P2 |
| **UI-05F** | 经济长尾 | `black_store_panel.py`（黑市货架/购买）、`pay_panel.py`（充值/钱包）、`exchange_panel.py`（活动兑换/十载共此约/回归奖励）、`goods_info_panel.py`（物品详情弹窗） | `lt_f_economy.py` | 3.0 | MOD-09 | P2 |
| **UI-05G** | 社交·系统 | `ranking_panel.py`（排行）、`community_panel.py`（社区/聊天）、`guide_panel.py`（引导）、`title_skin_panel.py`（称号/外观） | `lt_g_misc.py` | 3.5 | 可 require 的模型/契约 | P2 |
| **UI-05H** | 长尾扫尾 | 剩余零星屏/弹窗：`misc_dialogs.py`（Binding/ShiMing/Archive/Update/Agreement 等次要弹窗，按 res/Layer 清单逐屏加函数） | `lt_h_sweep.py` | 3.0 | 按屏 | P3 |
| **UI-05Z** | 聚合收口 | 不改屏：`probes/ui/run.py` 增 `--panels all`（默认 no-arg 仍 UI-01 不动）；`panels/__init__.py` 导出全部新 panel；`run_tests.py` 加 `ui_panels_all` 项（28 项）；各 `lt_*.py` 汇总报告 | （改 `run.py`） | 1.0 | 依赖 A–H 全部 done | P2 |

合计：5.0+3.5+3.0+4.5+3.5+3.0+3.5+3.0+1.0 = **30.0 人日**（与原 UI-05 估时一致）。

## 2. 每张子卡的 owned_paths（精确到文件，互不交叠）

| 子卡 | owned_paths |
|---|---|
| UI-05A | `pc_client/ui/panels/shenbing_panel.py`、`self_created_panel.py`、`fistfoot_panel.py`、`practice_panel.py`、`pc_client/probes/ui/lt_a_cultivation.py` |
| UI-05B | `pc_client/ui/panels/homeland_panel.py`、`house_skin_panel.py`、`homeland_life_panel.py`、`pc_client/probes/ui/lt_b_homeland.py` |
| UI-05C | `pc_client/ui/panels/biwu_panel.py`、`lunjian_panel.py`、`pvp_match_panel.py`、`pc_client/probes/ui/lt_c_pvp.py` |
| UI-05D | `pc_client/ui/panels/challenge_map_panel.py`、`dream_panel.py`、`inherit_panel.py`、`teacher_build_panel.py`、`exam_panel.py`、`pc_client/probes/ui/lt_d_challenge.py` |
| UI-05E | `pc_client/ui/panels/tujian_panel.py`、`chessboard_panel.py`、`gambling_panel.py`、`minigame_panel.py`、`pc_client/probes/ui/lt_e_collection.py` |
| UI-05F | `pc_client/ui/panels/black_store_panel.py`、`pay_panel.py`、`exchange_panel.py`、`goods_info_panel.py`、`pc_client/probes/ui/lt_f_economy.py` |
| UI-05G | `pc_client/ui/panels/ranking_panel.py`、`community_panel.py`、`guide_panel.py`、`title_skin_panel.py`、`pc_client/probes/ui/lt_g_misc.py` |
| UI-05H | `pc_client/ui/panels/misc_dialogs.py`、`pc_client/probes/ui/lt_h_sweep.py` |
| UI-05Z | `pc_client/probes/ui/run.py`、`pc_client/ui/panels/__init__.py`、`pc_client/run_tests.py`、`pc_client/tests/**` |

> 注：A–H 可 4–8 路并行（不同文件）；Z 最后串行。若同时要跑两个 UI 组会话，建议 `--agent ui-05a` / `ui-05b` 独立命名。
> 全部 `verify` 一条命令（各自探针 rc=0）；Z 的 verify 为 `pc_client/probes/ui/run.py --panels all`（默认无参分支必须仍 PASS）。

## 3. 每卡交付物 / 验收模板（写入建卡时各卡 prompt）

- **交付物**：每组 3–5 个 panel 文件（自包含 QWidget，构造入参 `(role_handle=None, parent=None)` 风格对齐 UI-02/03）+ 一个 `lt_<组>.py` 探针 + 面板信号/回填。
- **验收**：每屏「能打开（offscreen 实例化+show 不崩）→ 读原版数据（列表/字段非空或合法空态）→ 核心按钮生效（至少 1 个真实模型调用产生可观测变化，如 `addAttr/接任务状态变更/购买扣款/领奖入账/存档字段写回`）」；每屏 ≥3 条断言，核心行为不得 grep 代替；连续跑 2 轮一致。
- **探针约定**：`QT_QPA_PLATFORM=offscreen`；BootRuntime 装配（含 `LogSystem`/`PopText` 静默层已由 boot 提供）；状态改动尽量在探针临时 saves 或跑后还原；要求：探针 rc=0 且最后打印 `RESULT: PASS`。
- **屏与模型对应（已验收模块可直接复用）**：
  - A：神兵 `ShenBing` 特效表/装备写 `_shenbingCache`→`final_attr('atk')`；自创 `ZhaoCreator/SkillCreator`；拳脚 `FistFootSystem` 天赋；练功/打坐 `ActiveZhaoPractice`/`ActiveSkillPractice`。
  - B：`HomelandAttr`、`FurnitureModel:dinner`、`get_user_map/putin_furniture/add_employee`（私服 7917 或本地模型，探针内按模型可用性选择并注明）。
  - C：`BiWu` 离线模式（`_force_offline_pvp`）、`ReplayPVPBattleRunner`、PVP `Net.request` 只连 127.0.0.1:7900（复用 MOD-08 守卫模式，不得拨官方）。
  - D：`ChallengeMapBuilder("hdfb0505")`、`DreamSystem:createMap(1)`、`Inherit:createSeniorRole`、`TeacherBuildSystem:create`、`Exam`。
  - E：`TuJianUtil`、`Chessboard`/`GamblingHouse`/`MiniGame` 模型可 require + 读配置表；无可运行模型时按「可打开+合法空态」降级并标注 `[辅助]`。
  - F：`Store` 黑市货架/`black_market_store`、`Pay`/钱包、活动兑换契约（grep 只作辅助）；100% 走真实模型或 127.0.0.1:7900。
  - G：`RankingUI`/`CommunityUI` 对应模型可 require + 读表；无模型按空态降级标注 `[辅助]`。
  - H：次要弹窗逐个 `create/show` 不崩；超出标题的屏幕进 H 的 `misc_dialogs.py` 集中登记。
- **越界提醒**：UI-05 组不得改 `pc_client/ui/widgets/**`、`theme.py`、`main_window.py`（UI-01 冻结）；公共 helper 若必须新增，放进组内 panel 文件或 Z 统一挪 `ui/panels/_shared.py`（Z 拥有）。

## 4. 建卡动作（确认后执行）

1. `pm/board.json`：UI-05 置 `blocked={"reason":"已拆分为 UI-05A..H + UI-05Z，见 pm/tasks/UI-05-split-plan.md；M3 后逐组 unlock"}`；新增 9 张卡（A–H 各 `blocked: 等 M3`、`depends_on: ["INT-05"]`；Z `depends_on: ["UI-05A".."UI-05H"]`），各写 `pm/tasks/<ID>.md`。
2. 估计：36→45 卡盘，总人日 150.7 不变（30.0 拆分守恒）。
3. M3 宣布且 INT-05 验收后：`pm.py unblock UI-05A … UI-05H` → 按 P1(A/D/C/B) 先派 4 路并行；E/F/G 次之，H 最后，Z 收口。
