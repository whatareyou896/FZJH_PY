# CORE-03 · third.* 库 shim

- 波次：W1　估时：2.5 人日　可选：False
- 依赖：CORE-00
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/20_third.lua`

- `pc_client/probes/third/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- rx / async / coroutine / encryptor / json / http / module / cache / Random / inherit / dotween(空桩) / tableProxy / tableToString / class

## 验收

- json.encode/decode 与 Python json 对拍 20 例全等
- rx 建流并在 tick 派发（或明确退化直通）
- third.class / third.inherit 行为与原版一致（3 例）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/third/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 补 third.* 层：原版在 apk_official_decrypted/assets/src/third/（rx 2318 行、json 388、TableToString 374、http 350、module、async、coroutine、encryptor、cache、Random、inherit、tableProxy、encryptedTable、dotween）。写 shims/20_third.lua：能用纯 Lua 实现的直接 require 原文件（json/TableToString/class/inherit/Random/encryptor），依赖宿主能力的（rx/async/coroutine/module 调度、dotween、tableProxy 加密）给可运行的最小实现或明确退化（恒等/直通）并写注释。验收 pc_client/probes/third/run.py：json 对拍 20 例、rx 流派发 1 例、class/inherit 3 例，退出码 0。只改 shims/20_third.lua（可新增 probes/third/）。

## 收尾（照做）

1. `python pm/pm.py claim CORE-03 --agent <你的名字>`
2. 写 `pm/progress/CORE-03.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-03`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-03`
