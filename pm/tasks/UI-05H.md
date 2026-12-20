# UI-05H · UI-05H 长尾界面·扫尾（次要弹窗/零星屏）

- 波次：W6+　估时：3.0 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/misc_dialogs.py`
- `pc_client/probes/ui/lt_h_sweep.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- misc_dialogs.py（≥8 个次要屏/弹窗）
- pc_client/probes/ui/lt_h_sweep.py

## 验收

- lt_h_sweep.py rc=0 RESULT: PASS，两轮一致
- 逐屏 offscreen 打开不崩 + 对象非空；清单写入进度卡

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_h_sweep.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组做扫尾：在 misc_dialogs.py 内按 res/Layer 清单逐屏补次要弹窗/零星屏（候选：BindingMailUI/BindingShiMingInfoUI/ArchiveUI/UpdateUI/AgreementUI/RetrieveArchiveUI/SetNameUI/SwitchServerUI/QALayer/Other 等，覆盖 ≥8 个屏），每个提供 create(parent=None)/show 入口；探针逐个 offscreen 实例化+show 不崩、返回对象非空，能读数据的读表；每屏只做「可打开+合法空态」级断言并逐屏列出；不得碰他人 panel 文件。只改本卡 2 个文件。

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。
- 2026-12-20 12:20 QA 审计（1200）硬要求：① ≥8 屏/弹窗各有「打开 + 数据/对象非空 + 真实动作」断言，逐屏清单入进度卡；② 禁止恒真 `>=0` / `~= nil` 充当主断言（对象须校验类型/关键字段）；③ 同 E 的隔离/所有权要求。

## 收尾（照做）

1. `python pm/pm.py claim UI-05H --agent <你的名字>`
2. 写 `pm/progress/UI-05H.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05H`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
