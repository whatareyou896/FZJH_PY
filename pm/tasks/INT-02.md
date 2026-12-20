# INT-02 · 回归测试套件

- 波次：W5　估时：2 人日　可选：False
- 依赖：各 MOD
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/tests/**`
- `pc_client/run_tests.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 一条命令跑全量：公式 23 例、属性 9 例、战斗固定种子 3 场、任务/背包/商店/地图断言

## 验收

- run_tests.py 全绿退出码 0；单测失败时非 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 建回归套件：收集 probes/*/run.py 与 role_host/lua_host 自检，统一 pc_client/run_tests.py 一条命令跑完并汇总 PASS/FAIL，失败退出码非 0。输出 pc_client/tests/test_report.md（reports/ 只读，勿写入）。

## 收尾（照做）

1. `python pm/pm.py claim INT-02 --agent <你的名字>`
2. 写 `pm/progress/INT-02.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-02`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept INT-02`
