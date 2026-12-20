# UI-05E · UI-05E 长尾界面·图鉴与棋牌小游戏

- 波次：W6+　估时：3.5 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/tujian_panel.py`
- `pc_client/ui/panels/chessboard_panel.py`
- `pc_client/ui/panels/gambling_panel.py`
- `pc_client/ui/panels/minigame_panel.py`
- `pc_client/probes/ui/lt_e_collection.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- tujian_panel.py / chessboard_panel.py / gambling_panel.py / minigame_panel.py
- pc_client/probes/ui/lt_e_collection.py

## 验收

- lt_e_collection.py rc=0 RESULT: PASS，两轮一致
- 每屏 ≥3 断言；无模型为空态降级并注明

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_e_collection.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 4 屏：① tujian_panel.py 图鉴/成就（TuJianUtil/AchievementSystem 读表/解锁点）；② chessboard_panel.py 象棋（Chessboard 模型可 require + 读配置）；③ gambling_panel.py 赌坊（GamblingHouse）；④ minigame_panel.py 小游戏入口（MiniGame）。无可运行模型时按「可打开+合法空态」降级并在进度卡标注 [辅助]，不得 grep 冒充主断言。只改本卡 5 个文件。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。
- 2026-12-20 12:20 QA 审计（1200）硬要求：① 复用 probes/_common.py 的 chk/LocalServer，不得再拷；② 每屏 ≥3 项真实模型断言（图鉴读表/棋牌状态机真实推进），grep 仅 [辅助]，禁止恒真断言（>=0 / ~= nil 当主断言）；③ TemporaryDirectory 隔离 saves，禁止写 jhserver/data/**；④ owned_paths 仅 4 面板 + lt_e_collection.py，不得改 run.py/__init__.py/run_tests.py（归 UI-05Z）。

## 收尾（照做）

1. `python pm/pm.py claim UI-05E --agent <你的名字>`
2. 写 `pm/progress/UI-05E.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05E`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
