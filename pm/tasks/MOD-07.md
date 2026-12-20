# MOD-07 · 家园系统（headless）

- 波次：W5　估时：3.5 人日　可选：False
- 依赖：CORE-05, CORE-02, CORE-04
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/homeland/**`
- `pc_client/shims/requests/mod_homeland.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 地皮/家具/仆人/门客/管家/生活产出 headless 验证
- 与 homeland_* 接口对齐

## 验收

- 买地、摆家具、派仆人各 1 例
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/homeland/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做家园探针：范围 apk_official_decrypted/assets/src/app/models/HomelandModel/(17.1k行,36文件) 及 related presenters，接口契约看 jhserver/fz_api/homeland_land.py、homeland_furniture.py、homeland_person.py、homeland_life.py。目标 headless 验证地皮/家具/仆人/门客/生活产出核心操作。缺的公共 shim 写 pc_client/shims/requests/mod_homeland.lua。验收 pc_client/probes/homeland/run.py 退出码 0。

## 总头检视备注

- 2026-12-20 08:25 总头检视（R12/R9/R16）：① 买地/摆家具/派仆人各 1 例须为真实模型调用行为断言（grep 契约仅辅助）；② 勿改 jhserver/data/**（必须改写须 finally 还原）；勿拷 LocalServer/chk，不写死 E:/ 绝对路径（用 PC_CLIENT_DIR）；③ 缺口只写 pc_client/shims/requests/mod_homeland.lua；④ 验收后由总头开 INT-02H 把 probes/homeland 纳入 run_tests.py。

## 收尾（照做）

1. `python pm/pm.py claim MOD-07 --agent <你的名字>`
2. 写 `pm/progress/MOD-07.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-07`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-07`
