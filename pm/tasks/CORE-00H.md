# CORE-00H · shim 热修：pairs 尊重 __pairs（Lua5.2 兼容）

- 波次：W0　估时：0.2 人日　可选：False　（热修卡，由总头 2026-12-19 登记）
- 依赖：无　owner：core

## 背景

原版 `third.inherit` 生成的 Role 实例把字段存在 `rawget(self,"__inherit").values`，靠 `__pairs` 遍历
（原版 LuaJIT 带 LUA52COMPAT / Cocos 行为）。lupa 的纯 Lua 5.1 `pairs()` 不认元方法，导致
`Role:trimRoleData()` 的 `pairs(data)` 只看到 `__inherit` 一个键，存档为空壳。

## 改动

- `pc_client/shims/00_env.lua`：重定义全局 `pairs` —— `type(t)=="table"` 时先看 `rawget(t,"__pairs")`，
  再看 `getmetatable(t).__pairs`，否则走原始 pairs。

## 验收

- `D:/software/python/python pc_client/role_host.py` → 输出与基线一致、9/9 PASS
- `D:/software/python/python pc_client/probes/storage/run.py` → RoleData 179 字段
