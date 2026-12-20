# UI-06B · 阶段1·51 面板分组注册 + 13 核心面板动作接线

- 波次：W7　估时：1.2 人日　可选：False
- 依赖：UI-06A
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/main_window.py`
- `pc_client/ui/panels/__init__.py`
- `pc_client/ui/panel_wiring.py`
- `pc_client/probes/ui/lt_gui_panels.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- ui/main_window.py：分组导航（分组标题/分组切换均可）＋兼容旧 add_panel/show_panel/panel/panel_names API
- ui/panels/__init__.py：PANEL_GROUPS / ALL_PANELS 全量 51 面板清单（核心 A 6 + 核心 B 7 + 战斗演出入口 + 长尾 A–H 35）与工厂
- ui/panel_wiring.py：wire_all(win, host)：把核心 13 面板信号接到 GameHost/原版模型（任务接/交、地图移动/挂机计时、商店购买、活动签到、设置存档导出导入、邮件读/领、属性加点+saveRole、背包穿脱/使用、武学准备/升级、经脉冲穴等真实动作；接不了的显式标 [展示]）；结果主线程回填并刷新 HUD/货币/背包；末尾 try hook wire_longtail
- probes/ui/lt_gui_panels.py：offscreen 探针

## 验收

- lt_gui_panels.py PASS：主窗口注册 51 面板（分组/计数正确）且逐个 show_panel 不崩；核心 13 面板各至少 1 条真实动作断言（信号→原版模型状态变化→面板回填，如接任务 state 6→5、buyGoods 扣款入包、zip 导入导出、加点落盘）
- 不回归：run_tests.py --only ui ui_panels_a ui_panels_b ui_fight_demo 与 lt_a..h 全 PASS（面板构造签名不变）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_gui_panels.py`

## 给这个 agent 的指令

阶段 1 第二张卡（依赖 UI-06A 验收后）。在 E:/PythonProject/fzjh_re/pc_client：① ui/main_window.py 扩分组导航（保持旧 add_panel/show_panel/panel/panel_names 兼容，新增分组 API 如 add_group(title, [(name,title,widget),...]) 或 add_panel(..., group=)）；② ui/panels/__init__.py 定义 PANEL_GROUPS / ALL_PANELS：核心A（login/hud/attr/bag/skill/meridian 6）、核心B（task/map/store/activity/settings/mail/dialog 7）、战斗演出入口（FightPanel/FightView）、长尾 A–H 的 35 面板（shenbing/self_created/fistfoot/practice、homeland/house_skin/homeland_life、biwu/lunjian/pvp_match、challenge_map/dream/inherit/teacher_build/exam、tujian/chessboard/gambling/minigame、black_store/pay/exchange/goods_info、ranking/community/guide/title_skin、misc_dialogs 8 个弹窗按需入口），全部已可 import；③ 新增 ui/panel_wiring.py：wire_all(win, host) 把核心 13 面板的信号接到 host（host 由 UI-06A 提供：GameHost；面板已有信号名参考各 panel 与对应 probes/ui/run.py、probes/ui/lt_*.py 的宿主写法），真实动作走原版模型/host 网络并回填面板、刷新 HUD/货币/背包；不能接的按钮/面板显式标 [展示] 不假装；末尾 try: from ui.panel_wiring_lt import wire_longtail; wire_longtail(win, host) except ImportError: pass；④ 新增 probes/ui/lt_gui_panels.py（offscreen：用 GameHost / 本地档，验证 51 面板注册+逐个 show 不崩，核心 13 面板每面板≥1 真实动作断言，两轮一致 RESULT: PASS）。只改 4 个 owned 文件；不改 main.py（UI-06A 已预留 wire_all 调用）与各 panel 内部文件。自检 D:/software/python/python pc_client/probes/ui/lt_gui_panels.py。

## 总头检视备注

- 2026-12-20 14:30 总头拆阶段1卡：全量 51 面板注册进主窗口 + 核心 13 面板信号→模型真实接线（P0-2）。

## 收尾（照做）

1. `python pm/pm.py claim UI-06B --agent <你的名字>`
2. 写 `pm/progress/UI-06B.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06B`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
