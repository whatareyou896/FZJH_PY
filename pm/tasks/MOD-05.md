# MOD-05 · 地图 / 行动 / 移动 / 挂机（headless）

- 波次：W3　估时：7 人日　可选：False
- 依赖：CORE-02, CORE-04, MOD-01
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/map/**`
- `pc_client/shims/requests/mod_map.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 地图节点图与移动（走原版条件/结果表 res/script/map）
- 行动力/时间推进
- 挂机计时与产出结算
- MapRole 队伍/状态

## 验收

- 从起点走到相邻节点成功（条件不足则失败）1 例；挂机 60s 产出 1 例；行动力扣减 1 例
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/map/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做地图/挂机探针：范围 apk_official_decrypted/assets/src/app/models/map/(33.0k行,58文件：MapHandle、MapRole、UserMap 等)、models/Action/(13.0k,45)、presenters/Map、presenters/MapRole，数据表 res/script/map/、res/script/newmap/、res/script/map/mapConditionAndResult。参考 reports/任务地图挂机系统.md。目标 headless 验证：地图移动（含 condition/result 判定）、行动力扣减、挂机 setTime 推进 60s 后的产出结算。缺的公共 shim 写 pc_client/shims/requests/mod_map.lua。验收 pc_client/probes/map/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-05 --agent <你的名字>`
2. 写 `pm/progress/MOD-05.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-05`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-05`
