# CORE-00 · 拆分 bootstrap.lua 为 shims/*.lua + 注册表

- 波次：W0　估时：0.5 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/**`
- `pc_client/lua_host.py`
- `pc_client/bootstrap.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/shims/{00_env,10_cc,20_third,30_helper,40_storage,50_net,60_bus}.lua
- pc_client/core/loader.py
- pc_client/shims/README.md（所有权表）

## 验收

- D:/software/python/python pc_client/role_host.py 仍 9/9 通过
- 旧 import 路径兼容（bootstrap.lua 保留转发）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/role_host.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 里，把现有 bootstrap.lua(222行) 按职责拆成 pc_client/shims/ 下 00_env / 10_cc / 20_third / 30_helper / 40_storage / 50_net / 60_bus 七个文件 + core/loader.py 按序加载。保持 lua_host.py、role_host.py 现有接口不变，role_host.py 必须仍输出 9/9 校验通过（用 D:/software/python/python 跑）。写 shims/README.md 说明每个文件的 owner 与"其他 agent 只能读、缺口写 shims/requests/<module>.lua"的约定。只改 pc_client/ 下自己的文件，apk_official_decrypted/ 与 jhserver/ 只读。

## 收尾（照做）

1. `python pm/pm.py claim CORE-00 --agent <你的名字>`
2. 写 `pm/progress/CORE-00.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-00`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-00`
