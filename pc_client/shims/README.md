# pc_client/shims/ —— shim 层所有权表与加载顺序

> 由 `pc_client/core/loader.py`（`SHIM_ORDER`）按序 dofile；`bootstrap.lua` 仅为兼容转发入口。
> **全部 shim 文件归 core agent 独占**；其他 agent 只读，发现缺口写 `pc_client/shims/requests/<module>.lua`（见 `pm/templates/shim_request-template.lua`）。

## 加载顺序与职责（顺序不可随意调：后层可依赖前层）

| # | 文件 | 当前内容 | 后续任务 | owner |
|---|------|----------|----------|-------|
| 1 | `00_env.lua` | 第 0 节 **Lua 5.1 专有 API 垫片**（`unpack/loadstring/math.mod/table.maxn/table.getn/setfenv/getfenv/module/debug.traceback` 参数转置）；目录全局（`PC_ROOT/PC_CLIENT_DIR/PC_SHIMS_DIR/PC_ASSETS`）、`constants.lua`、`MapIsEmpty/clone/tableCover/switch/string.split/table.keys/table.length`、**`pairs` 认 `__pairs`**（CORE-00H）、**`require` 兼容 `.lua` 后缀**（CORE-00I）、`PRINT_MODE/ROLE_AGE_LIMIT/DEBUG_MODE`、时间函数、`printTable`、dofile 原版 `extends/{tableEx,StringEx,MathEx}.lua` + `cocos/cocos2d/functions.lua` | 定稿（改动须走热修卡） | core |
| 2 | `10_cc.lua` | **已完成 CORE-02**：`_PC_CC` 调度器、`cc.Director`/Scheduler、`cc.Node`+30 余子类、`ccui.*`/`ccexp`/`display`、常量枚举、哑对象树、静默开关+监听收集、未知符号自动 stub、默认 `cc.UserDefault`/`cc.FileUtils` | 冻结（扩展走新卡） | core |
| 3 | `20_third.lua` | `inherit/assertIsInstance/NewClass/class/abstract`、`requireWithEncrypt` | CORE-03 扩展（rx/async/coroutine/encryptor/json/http/module/cache/Random/dotween…） | core |
| 4 | `30_helper.lua` | **已完成 CORE-04**：`Helper = require("app.Helper")`（原版 2176 行 / 84 方法原样并入；附带原版 TableProxy 全局覆写）+ 4 处无头补丁（`isNan` 数值语义、`mathCeil/mathRound`、全局别名 `mathFloor/mathCeil/mathRound/getRange`、`getValueFromScript` 别名） | 定稿（改动须走热修卡） | core |
| 5 | `40_storage.lua` | **已完成 CORE-01**：双模式 —— 无 `_PC.storage` 为内存桩；有则走原版 `require("app.DataBase")` + 原版 `md5`/`tableToString`，把 `cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py`（落盘 `pc_client/saves/`，JHHU02 容器） | 冻结 | core |
| 6 | `50_net.lua` | `HttpManager` 空桩 | CORE-05 真实化（cc.XMLHttpRequest 线程池 + 加解密 + 签名 + 握手） | core |
| 7 | `60_bus.lua` | **已完成 CORE-04**：`socket.gettime/sleep` 兼容、原版 `MainCoroutinePool`/`BlockCoroutinPool`（`CoroutinePool:create()`）/`CoroutineStack`/`MessageCenter`、`Game` 钩子桩（`addBlockAsyncFunc/schedule/unschedule/setLogicLoop/setRenderLoop/setTime/getTime`）、`MainControllLayer` 桩、`_PC_BUS.step(dt)` 帧推进（控制面 `core/loop.py`） | 定稿（扩展走新卡） | core |

## 关键约定

1. **加载顺序=分层依赖**：`00_env → 10_cc → 20_third → 30_helper → 40_storage → 50_net → 60_bus`。
   `functions.lua`（提供最终版 `class/iskindof/clone/table.keys`）在 `00_env` 末尾加载，使其后的所有 shim 与业务模块都看到它。
2. **`cc.exports = _G`**：原版 Loader 全部写 `cc.exports.X = require(...)`，等价于写全局。
3. **模块一律 `require`，不要 `dofile`**：`dofile` 绕过 `package.loaded` 会重复执行模块（`Skill.lua` 会崩）。
4. **只读区**：`apk_decrypted/**`、`apk_official_decrypted/**`、`jhserver/**` 只读，要改行为只能在 shim 层包。
5. **缺口提交流程**：在 `pc_client/shims/requests/<module>.lua` 写清「哪个全局/函数、原版在哪行、期望语义、最小样例」，由 core 在对应 shim 落地后 `python pm/pm.py shim-done <module>.lua`。

## 自检

```bash
D:/software/python/python pc_client/core/loader.py          # 装配运行时 + 关键全局抽查
D:/software/python/python pc_client/core/loader.py --list   # 查看 shim 列表/大小/owner
D:/software/python/python pc_client/lua_host.py             # 第一步：公式 + 技能曲线
D:/software/python/python pc_client/role_host.py            # 第二步：Role 属性链 9/9
```

## 当前状态（2026-12-19 收尾）

- 已完成并通过 `--full` 回归：CORE-00（拆分）、CORE-00H（pairs `__pairs`）、CORE-00I（require `.lua` 后缀）、CORE-01（40_storage 真实化）、CORE-02（10_cc 无头运行时）、CORE-04（lua52 运行时 + 00_env 垫片 + 30_helper 原版并入 + 60_bus 真实化 + core/loop.py）。
- 运行时：**Lua 5.2**（lupa `lua52`，`PC_LUA_RUNTIME=51` 可回退对照，见 `pm/decisions/0002-lua52-runtime.md`）。
- 回归命令：`core/loader.py`（14/14，lua runtime: Lua 5.2）、`lua_host.py`（与基线逐字节一致）、`role_host.py`（9/9 与基线逐字节一致）、`probes/storage/run.py`（PASS）、`probes/cc/run.py`（41/41 PASS）、`probes/bus/run.py`（67/67 PASS）、`core/loop.py`（PASS）。
- 待做：CORE-03（20_third 其余库）、CORE-05（50_net）、CORE-06（boot），以及 MOD-01..10 / UI-01..05 / INT-01..04。
