# UI-05B · UI-05B 长尾界面·家园生活（家园/装修/生活产出）

- 波次：W6+　估时：3.5 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/homeland_panel.py`
- `pc_client/ui/panels/house_skin_panel.py`
- `pc_client/ui/panels/homeland_life_panel.py`
- `pc_client/probes/ui/lt_b_homeland.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- homeland_panel.py / house_skin_panel.py / homeland_life_panel.py
- pc_client/probes/ui/lt_b_homeland.py

## 验收

- lt_b_homeland.py rc=0 RESULT: PASS，两轮一致
- 每屏 ≥3 断言；涉及服务端状态时跑后还原

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_b_homeland.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 3 屏：① homeland_panel.py 家园（地皮/家具/仆人/门客 多 tab；HomelandAttr、FurnitureModel:dinner、get_user_map/putin_furniture/add_employee 模型或私服 7917 契约，模型可用性自判并在进度卡注明）；② house_skin_panel.py 装修/皮肤（ChangeHouseSkin）；③ homeland_life_panel.py 生活产出/派遣（管家/门客/派遣字段）。注意 jhserver 状态需快照+finally 还原（若真打 7917 私服）；只改本卡 4 个文件。

## 阻塞/门禁

- 已拆卡：等 M3 里程碑后由总头 unblock（lead @ 2026-12-20 11:25）

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。

## 收尾（照做）

1. `python pm/pm.py claim UI-05B --agent <你的名字>`
2. 写 `pm/progress/UI-05B.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05B`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
