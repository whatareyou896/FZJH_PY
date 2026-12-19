# MOD-04 · 任务系统（headless）

- 波次：W3　估时：4 人日　可选：False
- 依赖：CORE-02, CORE-04, MOD-01
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/task/**`
- `pc_client/shims/requests/mod_task.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 主线/支线任务 接取->条件判定->奖励发放->刷新
- 师门任务（TeacherBuildSystem）
- 日常任务（Task2）
- 任务存档字段回写

## 验收

- 接 1 个主线并推进 1 步；师门任务接/交各 1 例；奖励入包/入货币断言
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/task/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做任务系统探针：范围 apk_official_decrypted/assets/src/app/models/task/(13.9k行,31文件)、models/Task2/(2.9k,16)、presenters/Tasks/(1.1k)、models/TeacherBuildSystem、presenters/TeacherBuild。参考 fzjh_re/reports/任务地图挂机系统.md。目标 headless 验证：接任务->条件满足->领奖->任务状态回写；师门任务与日常任务各 1 条链路。缺的公共 shim 写 pc_client/shims/requests/mod_task.lua。验收 pc_client/probes/task/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-04 --agent <你的名字>`
2. 写 `pm/progress/MOD-04.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-04`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-04`
