# UI-05G · UI-05G 长尾界面·社交与系统（排行/社区/引导/称号外观）

- 波次：W6+　估时：3.5 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/ranking_panel.py`
- `pc_client/ui/panels/community_panel.py`
- `pc_client/ui/panels/guide_panel.py`
- `pc_client/ui/panels/title_skin_panel.py`
- `pc_client/probes/ui/lt_g_misc.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- ranking_panel.py / community_panel.py / guide_panel.py / title_skin_panel.py
- pc_client/probes/ui/lt_g_misc.py

## 验收

- lt_g_misc.py rc=0 RESULT: PASS，两轮一致
- 每屏 ≥3 断言；空态降级在进度卡标注

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_g_misc.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 4 屏：① ranking_panel.py 排行（RankingUI 对应模型/读表，或合法空态）；② community_panel.py 社区/聊天（CommunityUI）；③ guide_panel.py 引导（GuideSystem/GuideSystemUI）；④ title_skin_panel.py 称号/外观（TitleUI/SkinNewUI）。无运行模型按可打开+合法空态降级并标注 [辅助]。只改本卡 5 个文件。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。
- 2026-12-20 12:20 QA 审计（1200）硬要求：① 排行/社区若走私服端点，必须 HTTP 200 + errcode 0 + 可观测状态变化，grep 契约仅 [辅助]；② 称号/外观写回须读回验证（真实 setter/getter 或模型字段）；③ 同 E 的隔离/所有权/禁恒真断言要求。

## 收尾（照做）

1. `python pm/pm.py claim UI-05G --agent <你的名字>`
2. 写 `pm/progress/UI-05G.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05G`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
