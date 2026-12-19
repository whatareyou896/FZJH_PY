# MOD-10 · 挑战地图 / 梦境 / 传承 / 师门 / 杂项

- 波次：W5　估时：5 人日　可选：False
- 依赖：CORE-05, MOD-01, MOD-06
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/challenge/**`
- `pc_client/shims/requests/mod_challenge.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 挑战地图推进 1 关
- 梦境层数/奖励
- 传承/转生档案字段（nextRole）
- 师门建设（TeacherBuild）
- 科举/图鉴/挂机收益等杂项抽查

## 验收

- 各子系统 >=2 例断言
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/challenge/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做挑战地图/梦境/传承/师门/杂项探针：范围 apk_official_decrypted/assets/src/app/models/ChallengeMap/(6.1k)、DreamWorldModel/(5.9k)、models/inherit、models/TeacherBuildSystem、presenters/ChallengeMap、presenters/TeacherBuild，数据 res/script/challengeMap/、res/script/dreamworld/；服务端契约看 jhserver/fz_api/challenge_map.py、dream_world.py、inherit_skin.py、teacher_build.py。目标 headless 各 2 例断言。缺的公共 shim 写 pc_client/shims/requests/mod_challenge.lua。验收 pc_client/probes/challenge/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-10 --agent <你的名字>`
2. 写 `pm/progress/MOD-10.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-10`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-10`
