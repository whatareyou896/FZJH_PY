# 进度卡 · DOC-02 · 文档同步（CORE-04 后）

- agent: core　状态: 完成
- 相关文件：`pc_client/README.md`、`pc_client/shims/README.md`

## 做了什么

1. `pc_client/README.md`：
   - 标题/目标改为基座 CORE-00/01/02/04 已完成、运行时 **Lua 5.2**（`PC_LUA_RUNTIME=51` 回退，见 ADR-0002）。
   - 文件表更新：`core/loader.py`（lua52 默认）、`00_env.lua`（第 0 节 5.1 垫片）、`30_helper.lua`（原版 2176 行 + 4 补丁）、`60_bus.lua`（真实化）、新增 `core/loop.py`、`probes/bus/run.py`。
   - 运行段新增 `probes/bus/run.py`、`core/loop.py`。
   - 新增「CORE-04 协程/事件底座与原版 Helper」章节；「待办」刷新为 CORE-03/05/06、MOD/UI/INT。
2. `pc_client/shims/README.md`：
   - 加载顺序表第 1/4/7 行状态更新（00_env 垫片、30_helper 原版并入、60_bus 真实化）。
   - 「当前状态」段补 CORE-04、Lua 5.2 运行时、`probes/bus/run.py`（67/67）、`core/loop.py` 与后续待做。

## 怎么跑

- `D:/software/python/python pc_client/core/loader.py` → 7/7 shim，14/14 全局，lua runtime: Lua 5.2
