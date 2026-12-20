# UI-06D · 阶段1·长尾 35 面板核心动作接线（UI-05A–H → GameHost）

- 波次：W7　估时：1.0 人日　可选：False
- 依赖：UI-06B
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panel_wiring_lt.py`
- `pc_client/probes/ui/lt_gui_longtail.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- ui/panel_wiring_lt.py：wire_longtail(win, host)（被 wire_all 末尾 hook 调用）：把 UI-05A–H 的 35 面板核心动作接到 GameHost/原版模型/7900（神兵装备→atk 变化、自创/拳脚/练功状态、家园买地/产出、比武 7900 往返/领奖、挑战建图/梦境/传承/师门、图鉴/棋牌、黑市购买、声望/称号/皮肤写回、弹窗确定/取消）；不能接的屏显式标 [展示] 并在探针列出 wired/display 清单
- probes/ui/lt_gui_longtail.py：offscreen 探针

## 验收

- lt_gui_longtail.py PASS：35 面板全部可 show；A–H 每组 ≥2 个核心动作真实接线断言（模型状态变化/面板回填/真实 7900 往返），逐屏列 wired/display 清单；两轮一致
- 不回归：run_tests.py --only ui ui_panels_a ui_panels_b ui_fight_demo 与 lt_a..h 全 PASS

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_gui_longtail.py`

## 给这个 agent 的指令

阶段 1 第四张卡（依赖 UI-06B 验收后）。新增 pc_client/ui/panel_wiring_lt.py：wire_longtail(win, host)（UI-06B 的 wire_all 末尾 try hook 已预留）；参考各面板文件与对应的探针宿主写法（probes/ui/lt_a_cultivation.py … lt_h_sweep.py、probes/ui/run.py --panels B）把 UI-05A–H 的 35 个长尾面板核心信号接到 GameHost / 原版模型 / 127.0.0.1:7900（A 神兵装备→final_attr atk 变化、B 家园买地/dinner 产出、C 比武/论剑 7900 往返+领奖、D 挑战建图/梦境/传承/师门、E 图鉴/棋牌/赌坊、F 黑市购买 buy_black_goods、G 声望/称号/皮肤写回、H 弹窗确定/取消）；动作结果回填面板并刷新 HUD；不能接的按钮显式标 [展示] 不假装；网络只连本机、状态快照还原。新增 pc_client/probes/ui/lt_gui_longtail.py：offscreen 下逐屏 show_panel 不崩 + A–H 每组≥2 个真实动作断言 + 逐屏 wired/display 清单，两轮一致 RESULT: PASS。只改 owned_paths 2 个文件（不碰其他面板与 wiring 文件）。自检 D:/software/python/python pc_client/probes/ui/lt_gui_longtail.py。

## 总头检视备注

- 2026-12-20 14:30 总头拆阶段1卡：长尾 35 面板动作接线（P0-2 收尾，依赖 UI-06B；与 UI-06C 可并行）。

## 收尾（照做）

1. `python pm/pm.py claim UI-06D --agent <你的名字>`
2. 写 `pm/progress/UI-06D.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06D`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
