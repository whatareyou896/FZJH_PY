# HANDOFF · 接手下一位 agent 先读这个（更新：2026-12-19 21:xx）

> 框架用法见 `pm/README.md`；任务卡在 `pm/tasks/<ID>.md`；进度卡在 `pm/progress/`；本文件只写“现在在哪、怎么跑、踩过什么坑”。

## 1. 一句话状态

原版 Lua（解剖版 `apk_decrypted/assets`）已能在 **lupa + Lua 5.2** 里无头跑：**公式/属性链 → 最小角色存档 → 真实存档落盘/读档（跨进程）→ cc.* 无头运行时 → 协程/事件底座（原版 CoroutinePool/CoroutineStack/AsyncFunction/MessageCenter/scheduler）+ 原版 Helper 2176 行** 全部自检通过。全量 846 个 `app.models.*` 模块抽样 30/30 可 require（`--full` 数据见 §2 备注）。下游：third 其余库（CORE-03）/ 网络层（CORE-05）/ 启动链（CORE-06）/ 业务模块与 UI 尚未开工。

## 2. 已完成卡片（看板已 done）

| 卡 | 人日 | 内容 | 自检命令（全 rc=0） |
|---|---|---|---|
| CORE-00 | 0.5 | `bootstrap.lua` 拆成 `shims/00~60` 七个文件 + `core/loader.py`（`SHIM_ORDER`）| `pc_client/core/loader.py` |
| CORE-00H | 0.2 | `pairs()` 尊重 `__pairs`（`third.inherit` 实例字段遍历）| `probes/storage/run.py`（RoleData 179 字段）|
| CORE-01 | 2 | 真实存储：原版 `app.DataBase` + `md5` + `tableToString` + `JMForLua`(JHHU02 容器)；`cc.UserDefault/FileUtils` 落盘 `saves/`；zip 导入导出 | `pc_client/probes/storage/run.py` |
| CORE-00I | 0.2 | `require("script.x.y.lua")` 带 `.lua` 后缀兼容 | `probes/cc/run.py` 抽样 |
| CORE-02 | 4 | `10_cc.lua`（调度器/`cc.Director`/哑对象树/`ccui`/枚举/静默开关+监听收集/未知符号 stub）+ `core/cc_runtime.py` | `pc_client/probes/cc/run.py`（41/41）|
| DOC-01 | 0.3 | `pc_client/README.md`、`shims/README.md` 同步 | `core/loader.py` |
| DOC-02 | 0.3 | CORE-04 后再次同步 `pc_client/README.md`、`shims/README.md`（Lua 5.2、Helper 并入、60_bus/loop.py/bus 探针、待办刷新）| `core/loader.py` |
| **CORE-04** | **2.5** | **运行时切 lua52（00_env 垫片+ADR-0002）；`30_helper.lua` 并入原版 `app.Helper`（2176 行，4 处补丁）；`60_bus.lua` 原版协程池/阻塞栈/MessageCenter/Game 钩子 + `_PC_BUS.step`；`core/loop.py` MainLoop；`probes/bus/run.py`** | **`pc_client/probes/bus/run.py`（67 项）** |

累计 **10.0 人日 / 8 张卡**（含过程登记的 hotfix/文档卡）。看板：`D:/software/python/python pm/pm.py status`。
备注：CORE-04 的 `--full` 全量 models require = **804/846（95.0%）**，抽样 30/30；余下 42 个失败归因见 `pm/progress/CORE-04.md`（Game 桩缺 `isTesting/getChannelId` + Loader 期全局 `Decorator/OperationFactory/Task/AttrName/GameConst` → CORE-06；视图层 require → UI/boot；`require("socket")` → CORE-03/05）。

## 3. 必跑回归（改任何 shim 后）

```bash
cd E:/PythonProject/fzjh_re
P=D:/software/python/python
$P pc_client/core/loader.py          # 7/7 shim，14/14 全局，lua runtime: Lua 5.2
$P pc_client/lua_host.py             # 与重构前基线逐字节一致（/tmp/lh_before.txt 若还在；值应一致）
$P pc_client/role_host.py            # 9/9 PASS（atk=580.4919479 …）
$P pc_client/probes/storage/run.py   # RESULT: PASS
$P pc_client/probes/cc/run.py        # 通过 41 项
$P pc_client/probes/bus/run.py       # 通过 67 项（约 17s）
$P pc_client/core/loop.py            # 主循环冒烟 RESULT: PASS
$P pm/pm.py gate --full              # 只读区 + 回归
```
**解释器必须用 `D:/software/python/python`**（有 cryptography/lupa 2.9；默认 `python` 缺依赖）。

## 4. 下一步建议（W1→W2 关键路径）

1. **CORE-03**（2.5g，现在可领）：`20_third.lua` —— rx / async / coroutine / encryptor / json / http / module / cache / Random / dotween(空桩) / tableProxy / class。原版 `third.*` 大部分是纯 Lua，很多已能直接 `require`（TableProxy/Trie/CoroutinePool/CoroutineStack/AsyncFunction 已在 CORE-04 实测可加载）；逐个实测，只补缺的全局别名/桩。
2. **CORE-05**（3.5g，依赖 CORE-04 ✓ 和 CORE-03）：`50_net.lua` + `core/net.py` —— `cc.XMLHttpRequest`（线程池+主线程回调）→ 复用 `jhserver/fz_crypto.py`、`jhserver/boot_templates/`，接私服 `127.0.0.1:7900`。`MainLoop.tick` 每帧记得驱动网络回调队列；Http 层走 `MainCoroutinePool:addAsync` / `AsyncFunction`（yield 跨 xpcall 已 OK）。
3. **CORE-06**（5g，依赖 CORE-01..05）：`core/boot.py` 启动/登录链。已知 Loader 期全局缺口：`Game`(当前是 `60_bus.lua` 钩子桩，加载 `app.models.game.Game` 后整体替换，字段名一致) / `Task` / `Decorator` / `OperationFactory` / `defVars`(已有) / `AttrName` / `scheduler` / `GetColorList`(Definition.lua，Helper:getNoColorStr 用) 等；`app/views/layer/DialogLayer/DialogALayer.lua:97 classDefNodeGetInstance`、`app/Resource.lua:397 require("Layer/PartUI/PartUI.lua")`。**第一关先实测 `class("XxxLayer", cc.Layer)` 用原版 `functions.lua:class()` 继承哑 cc 类的行为**。
4. 解锁后可并行：MOD-01/02（探针型，不依赖网络）→ MOD-04/05/06 → UI-01…

## 5. 坑清单（血泪，别再踩）

- **运行时是 Lua 5.2（lupa.lua52），不是 5.1**：原因=原版协程在 `xpcall` 里 yield（真机 LuaJIT 语义）；5.1 会报 `attempt to yield across metamethod/C-call boundary`。`00_env.lua` 第 0 节垫片：`unpack/loadstring/math.mod/table.maxn/table.getn/setfenv/getfenv/module/debug.traceback(level,msg)`。`PC_LUA_RUNTIME=51` 可回退对照但协程会挂。详见 `pm/decisions/0002-lua52-runtime.md`。
- **`Helper` 是原版 `app.Helper` 本体**（`30_helper.lua` 只 `require` + 4 处补丁）：`Helper:isNan` 已改成数值语义（lupa 下 `tostring(0/0)=="-nan(ind)"`、`1/0=="inf"`）；`Helper:getOnlyId` 返回**数字**（从 2 起递增，非旧 shim 的 "pc_1"）；`Helper:getDef` 严格比较 `type`；`Helper:tableCover(srcTb, object)` 递归覆盖并返回 dst；`Helper:GetValueFromScript` 大写 G（另补小写别名）。`createEncryptTable` 被 `40_storage.lua` 覆盖为恒等，`requireWithEncrypt` 走原版 TableProxy（真代理）。
- **`30_helper.lua` 加载原版 Helper 的副作用**：它 `require("third.tableProxy.TableProxy")`，会**覆写全局 `pairs`/`ipairs`/`table.insert`/`table.remove`/`table.getn`/`clone`/`createSafeTable`**（与真机一致）。注意 `table.remove(t)` 不传 index 会报错（5.1/5.2 原生允许）；自己写 shim 要带 index。
- **lupa 互操作**：`L.eval` 只能表达式，语句块用 `L.execute`（注意不是 `g.execute`，globals 代理没这方法）；`g.eval` 也不存在，用 `L.eval`；Python 可调用对象在 Lua 里 `type()=="userdata"`；两个 `_LuaTable` 代理在 Python 里 `==` 比较的是代理身份 → 判等用 Lua 侧 `a == b` 或直接返回 Lua 布尔。
- **`Helper.tableCover(Helper, dst, src)`**：从 Python 调 Lua 方法表必须显式传 self。
- **方法必须 `require` 不能 `dofile`**（绕过 `package.loaded` 重复执行会崩）。
- **新运行时缺全局 `Skill`**：`GameLua` 会挂；裸 `open_runtime()` 不挂，属性链前要 `g.Skill = g.require("app.models.skill.Skill")`。
- **调度语义**（CORE-02 已定）：`delay=0` 首触发等一个 `interval`；`interval=0` 每帧；`repeat_n=9` 共 10 次；`node:onUpdate(fn)` 回调 `fn(dt)`。
- **`cc.Node` 会被 `app.extends.NodeEx` 打补丁**（`local Node = cc.Node; function Node:xxx()`）→ 哑节点实例 `__index` 动态查 class 表，别把方法拷进实例。
- **主循环语义**（CORE-04）：`_PC_BUS.step(dt)` = `_PC_CC.tick(dt)` → `CoroutineStack:resume()`（**返回 true 的帧占用逻辑循环，包括最后一个协程完成的那一帧**，下一帧才恢复）→ `Game.__logicLoop` 或默认逻辑循环（`MainCoroutinePool:update + BlockCoroutinPool:update`）→ `Game.__renderLoop`。`MainCoroutinePool:update` 每帧只 resume **队首**协程一次；`CoroutineStack:push` 在协程内调用会嵌套进当前栈并 yield 等待内层跑完。
- **CoroutineStack 会打印** `协程执行开始/完成`（原版行为）；`ErrmsgRecord:addErrmsg` 依赖 `Game:schedule`（60_bus 桩已提供）。
- **readonly 区**：`apk_decrypted/**`、`apk_official_decrypted/**`、`jhserver/**`（`pm.py submit` 会校验）。
- **提交被“越界”拦住**：说明你改了别的卡/shims 的文件。正确做法是让总头登记热修卡（参考 `CORE-00H/CORE-00I`）或扩权后重新 `claim`（CORE-04 就扩过 `30_helper.lua/loader.py/00_env.lua`）。

## 6. 文件地图（pc_client/）

```
core/loader.py       SHIM_ORDER + create_runtime()（装配唯一入口；默认 lua52，PC_LUA_RUNTIME=51 回退）
core/storage.py      Storage / open_runtime / lua_to_py / py_to_lua / norm_json
core/cc_runtime.py   CCRuntime(L)：tick/step/run_for/schedule/silent/listeners/stats
core/loop.py         MainLoop(L)：tick/step/run_for/run_until/drain、add_block/add_coroutine/add_async、
                     set_logic_loop/set_render_loop、count/pool_count/pending/stats/errors/reset、cc
shims/00_env.lua     环境基础（Lua5.2 垫片 / 常量 / extends / cocos functions / pairs __pairs / require .lua）
shims/10_cc.lua      cocos 无头运行时（CORE-02）
shims/20_third.lua   third 核心全局（inherit/assertIsInstance/NewClass/requireWithEncrypt；CORE-03 待扩）
shims/30_helper.lua  原版 app.Helper（2176 行）+ P1~P4 无头补丁（CORE-04）
shims/40_storage.lua 存储双模式（CORE-01 已完成）
shims/50_net.lua     HttpManager 桩（CORE-05 待做）
shims/60_bus.lua     原版 CoroutinePool/CoroutineStack/AsyncFunction 链 + MessageCenter + Game 钩子桩 +
                     MainControllLayer 桩 + socket.gettime + _PC_BUS（CORE-04）
probes/storage/run.py  probes/cc/run.py  probes/bus/run.py  已验收自检脚本
saves/               运行期存档目录（ignored：userdefault.json、luaTablePath/）
```

## 7. 看板与记录

- 任务板：`pm/board.json`（`pm.py status / ready / show <ID> / claim <ID> --agent <name> / submit / accept / reject / gate --full / daily`）。
- 进度卡：`pm/progress/<ID>.md`；决策记录：`pm/decisions/0001-framework.md`、`0002-lua52-runtime.md`；日报：`pm/daily/<date>.md`。
- 项目工作日志：`E:/PythonProject/.workbuddy/memory/2026-12-19.md`（追加）。
