# 进度卡 · CORE-00 · 拆分 bootstrap.lua 为 shims/*.lua

- agent: core　状态: 完成　提交: 2026-12-19

## 做了什么

- 新建 `pc_client/shims/`：`00_env / 10_cc / 20_third / 30_helper / 40_storage / 50_net / 60_bus` 七个分层文件（按原 bootstrap 222 行逐段搬家，逻辑未改）。
- 新建 `pc_client/core/loader.py`（`SHIM_ORDER` 唯一权威顺序、`SHIM_OWNERS`、`create_runtime()`、`build_pkg_path()`、`--list` / 自检 CLI）+ `core/__init__.py`。
- `lua_host.py` 改为 `from core.loader import create_runtime`，对外接口（`GameLua.calc/skill_exp/skill_lv/demo`）不变。
- `bootstrap.lua` 改为兼容转发器（按同一顺序 dofile 7 个 shim）；`shims/README.md` 写所有权表与缺口流程；`pc_client/README.md` 文件表同步。
- 看板修正：CORE-00 `owned_paths` 补 `core/loader.py`、`core/__init__.py`、`README.md`（原卡要交付却无所有权）。

## 怎么跑（全部 rc=0）

- `D:/software/python/python pc_client/core/loader.py` → 7/7 shim，14/14 关键全局 OK
- `D:/software/python/python pc_client/lua_host.py` → 输出与重构前逐字节一致
- `D:/software/python/python pc_client/role_host.py` → 输出与重构前逐字节一致，手算校验 9/9，RESULT: PASS
- 纯 `dofile bootstrap.lua` 兼容路径 → Helper/cc/User/常量均就位

## 未决 / 给下个 agent

- 加载顺序：`functions.lua`（覆盖 clone/class/table.keys）在 `00_env` 末尾加载，比原顺序提前，但两份基线输出完全一致。
- 无 shim 缺口。下一步 CORE-01（`40_storage.lua` + `core/storage.py`），CORE-02（`10_cc.lua` + `core/cc_runtime.py`）可并行领取。
