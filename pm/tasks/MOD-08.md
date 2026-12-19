# MOD-08 · 比武 / PVP / 论剑（headless）

- 波次：W5　估时：5 人日　可选：False
- 依赖：CORE-05, MOD-06
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/biwu/**`
- `pc_client/shims/requests/mod_biwu.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 离线模式（_force_offline_pvp）比武链路
- report_fight_result2 上报
- ReplayBattle 回放桩
- 不拨官方 119.23.215.99:9529

## 验收

- 离线跑一轮挑战->上报->领奖，全程只访问 127.0.0.1:7900
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/biwu/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做比武/PVP 探针：范围 apk_official_decrypted/assets/src/app/models/pvp1/(21.3k行,12文件)、models/BiWu、FightSystem 下 NetworkBattle/ReplayBattle 相关、presenters 相关；服务端契约看 jhserver/fz_api/biwu.py 的 ★ 注释。私服通过 _force_offline_pvp 把 PVP 置为离线模式，客户端不得访问官方 119.23.215.99:9529。目标 headless 验证 加入/发起挑战->战斗(MOD-06)->上报结果->领奖。缺的公共 shim 写 pc_client/shims/requests/mod_biwu.lua。验收 pc_client/probes/biwu/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-08 --agent <你的名字>`
2. 写 `pm/progress/MOD-08.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-08`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-08`
