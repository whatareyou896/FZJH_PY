# UI-05C · UI-05C 长尾界面·比武 PVP（比武/论剑/匹配战报）

- 波次：W6+　估时：3.0 人日　可选：True
- 依赖：INT-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/ui/panels/biwu_panel.py`
- `pc_client/ui/panels/lunjian_panel.py`
- `pc_client/ui/panels/pvp_match_panel.py`
- `pc_client/probes/ui/lt_c_pvp.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- biwu_panel.py / lunjian_panel.py / pvp_match_panel.py
- pc_client/probes/ui/lt_c_pvp.py

## 验收

- lt_c_pvp.py rc=0 RESULT: PASS，两轮一致
- 连接目标仅 127.0.0.1；比武至少 1 条真实往返或真实模型断言；每屏 ≥3 断言

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_c_pvp.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 基于 UI-01 widgets / UI-02/03 panel 风格新增面板（每屏一个自包含 QWidget 文件，构造 (role_handle=None,parent=None) 风格对齐现有 panels；图标用 panels/asset_icon.AssetIcons 读 pc_client/assets/index.json，缺资源纯文本降级；不做动效；不碰 panels/__init__.py、probes/ui/run.py、ui/widgets/**、theme.py、main_window.py、shims/**）。新增独立 offscreen 探针脚本（QT_QPA_PLATFORM=offscreen；from core.boot import BootRuntime 装配 + set_local_role + load_role；boot 已注入 PopText/RichPrint/LogSystem/AchievementSystem 静默层不用再兜底）。每屏 ≥3 条断言：① 能打开（offscreen 实例化+show 不崩）；② 读原版模型数据（非空或合法空态）；③ 核心按钮生效——至少 1 个真实原版模型调用产生可观测状态变化（grep/方法存在只能 [辅助] 不计失败）。探针连跑 2 轮输出一致、最后打印 RESULT: PASS、rc=0。 本组 3 屏：① biwu_panel.py 比武（上台/发起挑战/上报结果/领奖，离线模式 _force_offline_pvp，端到端建议走 Net.request → 127.0.0.1:7900 或复用 MOD-08 端点，socket 守卫仅白名单本机、绝不拨 119.23.215.99:9529）；② lunjian_panel.py 论剑；③ pvp_match_panel.py 匹配/战报列表。模型：BiWu、ReplayPVPBattleRunner、PVP pvp1。只改本卡 4 个文件。

## 阻塞/门禁

- 已拆卡：等 M3 里程碑后由总头 unblock（lead @ 2026-12-20 11:25）

## 总头检视备注

- 2026-12-20 11:25 总头：UI-05 拆分子卡（pm/plans/UI-05-split.md），等 M3 宣布后 unblock 派发；与其它 UI-05* 并行时不得改他人文件。

## 收尾（照做）

1. `python pm/pm.py claim UI-05C --agent <你的名字>`
2. 写 `pm/progress/UI-05C.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05C`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
