# UI-05J · UI-05C 热修：lt_c_pvp 状态路径适配 active role（create_role 后仍 PASS）

- 波次：W7　估时：0.2 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/ui/lt_c_pvp.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- lt_c_pvp.py 的 biwu_state / misc_extra_state 读取与快照还原改为按当前 active role 解析：读 jhserver/data/users/<uid>/account_archive_state.json 的 active/slots 定位 roles/<roleId>/state/，无 active 则 legacy/state；快照/还原覆盖 active_role.json 与 active role 目录（新建即清）

## 验收

- 基线（无 active role）下 lt_c_pvp.py PASS（39 项）
- 先制造 active role（运行 main.py --smoke 或 create_role）后再跑 lt_c_pvp.py 仍 PASS，且跑后状态还原（无新建残留）
- 两轮一致 RESULT: PASS

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_c_pvp.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/probes/ui/lt_c_pvp.py 修状态路径敏感 bug：现象=运行 packaging/main.py --smoke 或任何 create_role 后（jhserver account_archive_state.json active=1 且存在 active_role.json/roles/<roleId>/），服务端把 lunjian_records 等写入 active role 的 state 目录，而探针仍读写 roles/legacy/state/biwu_state.json，导致「服务端 biwu_state.lunjian_records 计数 +1」断言失败。改法：在探针内实现 _resolve_role_state_dir()：读 jhserver/data/users/<uid>/account_archive_state.json → active 为真且有 slots[0].roleId 时返回 roles/<roleId>/state，否则 roles/legacy/state（兼容旧基线）；所有 biwu_state/misc_extra_state 的读/写/快照/还原都走该解析；快照含 active_role.json 与目标 state 文件（新建即清，finally 还原）。验收：① 基线（当前已还原）lt_c_pvp PASS；② 先跑一次 QT_QPA_PLATFORM=offscreen D:/software/python/python pc_client/packaging/main.py --smoke（制造 active role）再跑 lt_c_pvp 必 PASS（注意：main.py --smoke 会起 7900 并建角，跑完你探针内需还原你动过的状态，但 active role 目录可能由 smoke 留下——可在验收说明里列出清理步骤）；③ 两轮一致。只改该 1 个文件。

## 总头检视备注

- 2026-12-20 15:30 总头开卡（R27）：UI-06A 验收时暴露——create_role 后 lt_c_pvp 失败 38/39；还原 jhserver 基线（移走新建 role）后 39/39 PASS，确认是探针状态路径未适配 active role，非逻辑回归。

## 收尾（照做）

1. `python pm/pm.py claim UI-05J --agent <你的名字>`
2. 写 `pm/progress/UI-05J.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-05J`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
