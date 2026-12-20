# UI-05D · UI-05D 长尾界面·挑战/梦境/传承/师门/科举

- 波次：W6+　估时：4.5 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/challenge_map_panel.py`
- `pc_client/ui/panels/dream_panel.py`
- `pc_client/ui/panels/inherit_panel.py`
- `pc_client/ui/panels/teacher_build_panel.py`
- `pc_client/ui/panels/exam_panel.py`
- `pc_client/probes/ui/lt_d_challenge.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- challenge_map_panel.py / dream_panel.py / inherit_panel.py / teacher_build_panel.py / exam_panel.py
- pc_client/probes/ui/lt_d_challenge.py

## 验收

- lt_d_challenge.py rc=0 RESULT: PASS，两轮一致
- 每屏 ≥3 断言：挑战建图/梦境建层/nextRole 写回/gbpoint 写回各至少 1 条真实行为断言

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_d_challenge.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 5 屏：① challenge_map_panel.py 挑战图（ChallengeMapBuilder("hdfb0505") 86 房、entryRoom1/getRoom）；② dream_panel.py 梦境（DreamSystem:createMap(1) 7 房、MAX_FLOOR/楼层经验表）；③ inherit_panel.py 传承（Inherit、nextRole 字段写回）；④ teacher_build_panel.py 师门建设（TeacherBuildSystem:create、familyId=youxia、gbpoint/reputation 读写）；⑤ exam_panel.py 科举（Exam 模型/读表，无模型合法空态标注 [辅助]）。全部走 MOD-10 已验证模型。只改本卡 6 个文件。

## 阻塞/门禁

- 已拆卡：等 M3 里程碑后由总头 unblock（lead @ 2026-12-20 11:25）

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。

## 收尾（照做）

1. `python pm/pm.py claim UI-05D --agent <你的名字>`
2. 写 `pm/progress/UI-05D.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05D`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
