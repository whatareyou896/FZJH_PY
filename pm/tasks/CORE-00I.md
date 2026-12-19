# CORE-00I · shim 热修：require 兼容 .lua 后缀模块名

- 波次：W0　估时：0.2 人日　（热修卡，总头 2026-12-19 登记）
- 依赖：无　owner：core

## 背景
原版多处 `require("script.book.literary.lua")` / `require("script.exam.exam.lua")` 带 `.lua` 后缀；
Lua 5.1 原生 require 把点当目录分隔符 → 找 `res/script/book/literary/lua.lua` 失败。

## 改动
`pc_client/shims/00_env.lua` 末尾：包装全局 `require`，`name:sub(-4)==".lua"` 时先剥后缀 `pcall(require)` 成功则返回，否则回退原 require。

## 验收
- `D:/software/python/python pc_client/role_host.py` 9/9 PASS（与基线一致）
- `pc_client/probes/cc/run.py` 抽样 require 通过；`--full` 全量 models 780/846=92.2%
