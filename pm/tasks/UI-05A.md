# UI-05A · UI-05A 长尾界面·武学养成（神兵/自创/拳脚/练功打坐）

- 波次：W6+　估时：5.0 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/shenbing_panel.py`
- `pc_client/ui/panels/self_created_panel.py`
- `pc_client/ui/panels/fistfoot_panel.py`
- `pc_client/ui/panels/practice_panel.py`
- `pc_client/probes/ui/lt_a_cultivation.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- shenbing_panel.py / self_created_panel.py / fistfoot_panel.py / practice_panel.py
- pc_client/probes/ui/lt_a_cultivation.py（4 屏、每屏 ≥3 断言）

## 验收

- lt_a_cultivation.py rc=0 RESULT: PASS，两轮一致
- 神兵装备后 final_attr("atk") 有可观测变化；其余屏各有 1 个真实模型行为断言

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_a_cultivation.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 4 屏：① shenbing_panel.py 神兵（ShenBing/ShenBingEffct 特效表 84 条、装备写入 _shenbingCache、final_attr("atk") 变化）；② self_created_panel.py 自创武学（ZhaoCreator/SkillCreator）；③ fistfoot_panel.py 拳脚天赋（FistFootSystem 字段/分支）；④ practice_panel.py 练功/打坐/领悟入口（ActiveZhaoPractice/ActiveSkillPractice 可 require + 读表/状态）。全部走 MOD-03 已验证模型。只改本卡 owned_paths 5 个文件。

## 阻塞/门禁

- 已拆卡：等 M3 里程碑后由总头 unblock（lead @ 2026-12-20 11:25）

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。

## 收尾（照做）

1. `python pm/pm.py claim UI-05A --agent <你的名字>`
2. 写 `pm/progress/UI-05A.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05A`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
