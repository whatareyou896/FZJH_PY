# CORE-03 进度（core）

## 做了什么
- 扩写 `pc_client/shims/20_third.lua`：保留原 `inherit/assertIsInstance/NewClass/requireWithEncrypt`，新增全局 `third` 注册表，逐项登记 rx/json/encryptor/random/cache.lru/async/coroutine/module/http/dotween/tableProxy/TableToString/class。
- 纯 Lua 模块全部直接 `require` 原版（20 个模块实测全部可加载）；不复制原版代码，不重写公共 shim。
- rx：`CooperativeScheduler` 通过 `_PC_RX` 接入；仅当队列非空才挂一个 `_PC_CC` 每帧任务，空闲自动摘除，避免影响 CORE-02/04 的调度器残留断言。
- dotween 原版是纯 Lua，实测可 require 并运行（cc.Node 走 10_cc 哑对象），未按空桩退化。
- 新增自检 `pc_client/probes/third/run.py`：json 20 例对拍、rx 直通+tick 派发、class/inherit/NewClass 3 例。

## 怎么跑
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/third/run.py     # RESULT: PASS, rc=0
```
回归：`loader.py` 7/7、14/14；`lua_host.py`、`role_host.py` 9/9、`storage/run.py`、`cc/run.py` 41/41、`bus/run.py` 67/67、`loop.py` 全 rc=0。

## 未决 shim 缺口
- 全局 `json` 仍由 CORE-01 的 `40_storage.lua` 定义为存档桩（受所有权约束未改）；真实 JSON 在 `third.json`，网络层请用 `require("third.json.json")`。
- `third.http` 的 `cc.XMLHttpRequest` 仍无真实传输，归 CORE-05；`third.dotween` 的 UI 表现依赖后续 UI 层。
- 上游 rxi json 的已知退化：空表 encode 为 `[]`（对拍样本已规避，非本卡缺陷）。
