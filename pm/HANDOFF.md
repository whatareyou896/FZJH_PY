# HANDOFF · 接手下一位 agent 先读这个（更新：2026-12-19 21:45，CORE-07 与 MOD-03 已验收）

> 框架用法见 `pm/README.md`；任务卡在 `pm/tasks/<ID>.md`；进度卡在 `pm/progress/`；本文件只写“现在在哪、怎么跑、踩过什么坑”。

## 1. 一句话状态

原版 Lua（解剖版 `apk_decrypted/assets`）已能在 **lupa + Lua 5.2** 里无头跑：**公式/属性链 → 最小角色存档 → 真实存档落盘/读档（跨进程）→ cc.* 无头运行时 → 协程/事件底座 + 原版 Helper 2176 行 → 网络层（cc.XMLHttpRequest 线程池 + JMForLua JHHU02/FZJH03 + 响应签名 + exchange_publickey 握手）** 全部自检通过；私服 `127.0.0.1:7900` 上 `get_time / exchange_publickey / getWebConfig / create_account` 跑通（`probes/net/run.py` 47 项）。全量 846 个 `app.models.*` 抽样 30/30 可 require（CORE-04 `--full` = 804/846 = 95.0%）。当前：**done 17 卡 / 57.5 人日（39.3%）** —— CORE-00..07 全部完成，模块层 MOD-01/02/03/06，UI-01，DOC-01/02；无 review/claimed；**ready 9 张** = MOD-04（任务 4g）、MOD-05（地图/行动/挂机 7g）、MOD-07（家园 3.5g）、MOD-08（比武/PVP 5g）、MOD-09（活动/商城/钱包/邮件 6g）、MOD-10（挑战/梦境/传承/师门 5g）、**UI-02（核心界面组 A 8g，已解锁）**、UI-04（战斗演出 5g）、INT-04（2g，可选）。M1 无头核心只剩 MOD-04 + MOD-05；UI-03 等 MOD-04/05/09，INT-01..03 等 M1/M2 收口。

## 2. 已完成卡片（看板已 done）

| 卡 | 人日 | 内容 | 自检命令（全 rc=0） |
|---|---|---|---|
| CORE-00 | 0.5 | `bootstrap.lua` 拆成 `shims/00~60` 七个文件 + `core/loader.py`（`SHIM_ORDER`）| `pc_client/core/loader.py` |
| CORE-00H | 0.2 | `pairs()` 尊重 `__pairs`（`third.inherit` 实例字段遍历）| `probes/storage/run.py`（RoleData 179 字段）|
| CORE-01 | 2 | 真实存储：原版 `app.DataBase` + `md5` + `tableToString` + `JMForLua`(JHHU02 容器)；`cc.UserDefault/FileUtils` 落盘 `saves/`；zip 导入导出 | `pc_client/probes/storage/run.py` |
| CORE-00I | 0.2 | `require("script.x.y.lua")` 带 `.lua` 后缀兼容 | `probes/cc/run.py` 抽样 |
| CORE-02 | 4 | `10_cc.lua`（调度器/`cc.Director`/哑对象树/`ccui`/枚举/静默开关+监听收集/未知符号 stub）+ `core/cc_runtime.py` | `pc_client/probes/cc/run.py`（41/41）|
| CORE-03 | 2.5 | `20_third.lua` 直通原版 third：rx（CooperativeScheduler 按需挂 `_PC_CC` 每帧任务，空即摘除）/async/coroutine/encryptor/json/http/module/cache/Random/inherit/class/dotween/tableProxy/tableToString；全局别名 `Rx/AsyncFunction/Encryptor/Random/LRU/Http` | `pc_client/probes/third/run.py`（PASS）|
| DOC-01 | 0.3 | `pc_client/README.md`、`shims/README.md` 同步 | `core/loader.py` |
| DOC-02 | 0.3 | CORE-04 后再次同步 `pc_client/README.md`、`shims/README.md`（Lua 5.2、Helper 并入、60_bus/loop.py/bus 探针、待办刷新）| `core/loader.py` |
| **CORE-04** | **2.5** | **运行时切 lua52（00_env 垫片+ADR-0002）；`30_helper.lua` 并入原版 `app.Helper`（2176 行，4 处补丁）；`60_bus.lua` 原版协程池/阻塞栈/MessageCenter/Game 钩子 + `_PC_BUS.step`；`core/loop.py` MainLoop；`probes/bus/run.py`** | **`pc_client/probes/bus/run.py`（67 项）** |
| **CORE-05** | **3.5** | **`core/net.py`（requests 线程池 + `_PC_NET` 桥 + FZJH03 会话钥登记 + 签名校验）；`50_net.lua`（真实 `cc.XMLHttpRequest` + 主线程 pump + JMForLua JHHU02/FZJH03 + DOMAIN=私服 + 真实 json）；`probes/net/run.py`** | **`pc_client/probes/net/run.py`（47 项，自动拉起私服）** |
| MOD-01 | 5 | `probes/role/run.py`：默认档真实库存穿/卸剑 → `getCurrTypeByWeapon` 剑法/拳脚切换 + `final_attr("atk")` 与原版公式对拍；物品增删/堆叠/容量 8 例；缺口登记 `shims/requests/mod_role.lua` | `pc_client/probes/role/run.py`（PASS：装备/属性 6 项 + 物品 8 例）|
| MOD-02 | 4.5 | `probes/skill/run.py`：经验曲线 8+8 点、准备位 6 类/清位/依赖、等级上限联动、突破材料扣减与写回、自创武学入口；缺口登记 `shims/requests/mod_skill.lua` | `pc_client/probes/skill/run.py`（18 项 PASS）|
| UI-01 | 6 | `core/ui_bridge.py`（跨线程 post/post_delayed → Qt.QueuedConnection 主线程派发、防重入、shutdown 排空、Lua `_PC_UI` 表）+ `pc_client/ui/`（暗色武侠 QSS 主窗口/面板栈、虚拟列表/背包格/属性条/富文本/Toast/自绘弹窗队列/BindManager、demo 面板接真实 RoleHandle） | `pc_client/probes/ui/run.py`（offscreen，32 项 PASS）|
| CORE-06 | 5 | `core/boot.py` `BootRuntime`：按原版 `Loader.lua` 顺序注入 32 个全局（Definition/scheduler/GameChannelContext/Decorator/Collection/HttpManagerEx + Skill/Item/Role/Map/ShenBingEffct…），完整 `User:loadRole`（原版 `Role:init`，不再裁剪）；网络启动链：自动拉起私服 7900 → 握手 → get_token/get_time/getWebConfig/get_partition_list2 → download_user_file_2；落地 3 处 shim（60_bus Game 启动方法 + socket 进 package.loaded、10_cc device、00_env EMPTY_FUNC）；合并 mod_role/mod_skill 6 条缺口并 `shim-done`；`reports/shim_gaps.md` | `pc_client/probes/boot/run.py`（13 项 PASS；atk=533.741948 / lv=50 / name，3 次一致）|
| MOD-06 | 12.5 | `probes/fight/run.py` + `headless_fight.lua`：FightRunner 同拓扑的无头 PvE（HeadlessUpdater 10FPS 逻辑帧、EventSink 4526 条事件、AnimResManager 无头桩）；公式对拍 7/7、seed=42 1851 帧 LOSE、同种子轨迹哈希一致、seed=123 不同、qi 写回 Role | `pc_client/probes/fight/run.py`（PASS，两轮稳定）|
| CORE-07 | 1.5 | `core/replay.py`：`FixtureStore`（`pc_client/fixtures/<seq>_<endpoint>.json`）、`RecordingNet`/`ReplayNet`（离线回放桥）、`StartupChainRunner`（同一段 Lua 录制/回放启动链）、`UndefinedGlobalGuard`（`__index` 告警汇总）、`ReplayLogger`（LogSystem 落 `pc_client/logs/`）；fixtures 6 条 | `pc_client/probes/replay/run.py`（25 项 PASS：录制 6 接口→停服断网回放同 Role→告警/日志落盘）|
| MOD-03 | 7 | `probes/meridian/run.py`：经脉 8 脉冲穴/`dukangyin` 进 `final_attr('atk')`；神兵 84 特效/ATK 公式对拍/`_shenbingCache` 进 `final_attr`；拳脚天赋；自创武学 Zhou/SkillCreator；领悟境界表 1..9/残页 657/私服 6 端点契约；缺口登记 `shims/requests/mod_meridian.lua` | `pc_client/probes/meridian/run.py`（34 项 PASS，两轮稳定）|

累计 **57.5 人日 / 17 张卡**（含过程登记的 hotfix/文档卡）。看板：`D:/software/python/python pm/pm.py status`。
备注：CORE-07 不新增 shim 缺口（`pc_client/logs/` 已加入 `.gitignore`）；`shims/README.md` 缺口表新增 `mod_meridian.lua` PENDING（冲动全局 `Audio/PopText/XingZhenEffects`→10_cc 静默层、`Record` 写档链→CORE-01/06、`ShenBingEffct` 已被 CORE-06 覆盖；神兵缓存语义与领悟只在 client_fz 两条仅记录）；`mod_fight.lua` 仍 PENDING；`reports/shim_gaps.md` 剩 2 条 UI 层不阻塞缺口；`pc_client/README.md` 还停在 CORE-04 之后（可开 DOC 卡）；项目计划书 §0.1 已更新到 17 卡 / 57.5 人日。
CORE-04 的 `--full` 全量 models require = **804/846（95.0%）**，抽样 30/30；余下 42 个失败归因见 `pm/progress/CORE-04.md`（Game 桩缺 `isTesting/getChannelId` + Loader 期全局 `Decorator/OperationFactory/Task/AttrName/GameConst` → CORE-06；视图层 require → UI/boot；`require("socket")` → CORE-03/05）。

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
$P pc_client/probes/net/run.py       # 通过 47 项（约 3-5s；私服没开自动拉起 --port 7900 --no-relay，跑完关）
$P pc_client/probes/role/run.py      # MOD-01：PASS（装备/属性 6 项 + 物品 8 例）
$P pc_client/probes/skill/run.py     # MOD-02：18 项 PASS
$P pc_client/probes/ui/run.py        # UI-01：offscreen 32 项 PASS
$P pc_client/probes/boot/run.py      # CORE-06：13 项 PASS（启动链 + 网络闸门 + 3 次复跑；自动拉起私服）
$P pc_client/probes/fight/run.py     # MOD-06：PASS（公式 7/7 + 战斗 1851 帧 + 复现性 + 写回）
$P pc_client/probes/replay/run.py    # CORE-07：25 项 PASS（自动录制→停服断网回放同 Role）
$P pc_client/probes/meridian/run.py  # MOD-03：34 项 PASS（经脉/神兵/拳脚/自创/领悟）
$P pc_client/core/boot.py            # 单条启动到 Role 摘要（atk / lv / name）
$P pc_client/core/loop.py            # 主循环冒烟 RESULT: PASS
$P pm/pm.py gate --full              # 只读区 + 回归
```
**解释器必须用 `D:/software/python/python`**（有 cryptography/lupa 2.9；默认 `python` 缺依赖）。

## 4. 下一步建议（W1→W2 关键路径）

1. **下一步派发（ready 9 张，互不重叠）**：**MOD-04**（任务系统 4g，owner `mod-04`，own: `probes/task/**` + `shims/requests/mod_task.lua`）、**MOD-05**（地图/行动/移动/挂机 7g，owner `mod-05`，own: `probes/map/**` + `shims/requests/mod_map.lua`）——这两张收完 **M1 无头核心齐**；**UI-02**（核心界面组 A 8g，owner `ui-02`，own: `pc_client/ui/panels/**` + `pc_client/probes/ui/run.py`，已解锁）可与 MOD-04/05 并行；**UI-04**（战斗演出 5g，owner `ui-04`，own: `pc_client/ui/fight_view.py` + `pc_client/ui/fight_panel.py`（ui/ 根，不占 panels/**）+ `pc_client/probes/ui/fight_demo.py`；依赖 MOD-06 ✓）；其余 ready：MOD-07（3.5g）、MOD-08（5g）、MOD-09（6g）、MOD-10（5g）、INT-04（2g，可选）。**21:50 总头已调整 UI-02/UI-04 所有权（原本 UI-04 的 `ui/panels/fight_panel.py` 与 UI-02 的 `ui/panels/**` 重叠且两者缺自检脚本写权限，现四张两两无重叠，可同时 claim）。**
2. **在途 shim 请求（`pm.py shims` 2 条 PENDING）**：`mod_fight.lua`（AnimResManager 无头化桩 → 建议随 UI-04 或 core 热修卡合并）、`mod_meridian.lua`（`Audio/PopText/XingZhenEffects`→10_cc 静默层；`Record`→DataBase/HttpManagerEx；`ShenBingEffct` 已由 CORE-06 boot 覆盖）；合并后 `shim-done <name>`。`shims/README.md` 表已同步。
3. **CORE-07 提示**：`pc_client/fixtures/` 6 条启动链 fixture + `core/replay.py`；后续探针可用 `ReplayNet` 离线回放（无需私服进程）；`UndefinedGlobalGuard` 可挂进 boot/probes 抓未定义全局；`pc_client/logs/` 已被 `.gitignore`。
4. **UI 后续**：UI-03（核心界面组 B）等 MOD-04/05/09；UI-05 长尾按屏切块后置；INT-01/02/03 等 M1/M2 收口（打包 PyInstaller 未装，需 pip 或 embeddable Python）。
5. **流程不变**：每卡 `claim → 干活 + 自检 → 写 pm/progress/<ID>.md → submit`；总头 `accept/reject`；日终 `pm.py daily`；里程碑 `pm.py gate --full`。**新对话务必用不同 `--agent` 名**（如 `mod-04`/`mod-05`/`ui-02`）。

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
- **网络层（CORE-05）**：`PC_NET_ROOT="http://127.0.0.1:7900/"`、`DOMAIN="http://127.0.0.1:7900/api/v5/"`；`cc.XMLHttpRequest` 由 `50_net.lua` 真实化（`.response` 与 `.responseText` 同值；`registerScriptHandler(fn)` 仅完成时无参回调一次；`onreadystatechange(xhr)` 开头与结束各一次）；pump 是 `_PC_CC` 的每帧任务、队列空自动 `unschedule`（`_PC_CC.pending()` 保持 0）；worker 线程（`pc-http-*`）只跑 `requests` 不碰 Lua，Lua 回调只在主线程。
- **FZJH03 会话钥**：`exchange_publickey` 响应是 `JHHU02` 容器，解开后 `data` 是 JSON 字符串密钥表；`FZJH03` 的 `k` 是 **32 个 ASCII 字符直接作 AES-256 key 字节**（不是 hex 解码），iv=`PcIQIZifRalhZ88n`。解 `/api/v5/*` 必须用 `net.register_keys` 登记后的会话钥（`fz_crypto.decrypt` 自带的官服固定钥解不开）。
- **响应签名**：服务器只对非豁免 `/api/v5/*` 响应加 `time/nonce/signature`；`signature == md5(time & nonce & 原始响应hex文本 & T_TOKEN)`；豁免 `get_time/get_token/report_cheat/getWebConfig`。`create_account` 请求头 `userid`：-1 无档 / -3 带档 / >0 已有账号；`get_time` 是 GET，`create_account` POST 可带 FZJH03 加密 body。
- **js/json 与转发覆盖**：`50_net.lua` 把全局 `json` 从 `40_storage.lua` 的空桩换成原版 `third.json.json`，并让 `JMForLua` 优先走 `_PC_NET`；而 `Storage.attach(L)` 会重载 `40_storage.lua` 把它们改回旧版 → **`Storage.attach` 之后必须再 `NetRuntime(L)`**（其 `attach` 会触发 `_PC_NET_SHIM.reinstall()`；反序则重调 `net.attach(L)`）。
- **启动链（CORE-06）**：`core/boot.py` 的 `BootRuntime` 按原版 `Loader.lua` 顺序注入 32 个全局并走完整 `User:loadRole`（不再用 `role_bootstrap.minimalInit` 裁剪）；`Role:init` 会创建 `_skillBreakThroughSys` 等。补齐：`60_bus.lua` Game 桩 `getDomain()→http://127.0.0.1:7900/` / `getPlatformId/getVersion/getChannelId/getPackageId/isTesting` + `socket` 注册进 `package.loaded`；`10_cc.lua` 全局 `device`；`00_env.lua` `EMPTY_FUNC=function() end`。`probes/boot/run.py` 13 项 PASS（本地档 + 网络闸门 + 3 次复跑一致；自带拉起私服）。
- **剩余 shim 缺口（不阻塞 headless）**：`FubenClient` 缺 `getIdfv`、`app.Resource` 缺 `Layer/PartUI/PartUI.lua`；汇总在 `reports/shim_gaps.md`。`mod_role/mod_skill` 的 6 条已由 CORE-06 解决并 `pm.py shim-done`（`pm/shim_requests/*.done`）。
- **战斗系统（MOD-06）**：无头战斗用 `probes/fight/headless_fight.lua`（复刻 `FightRunner:newRun` 拓扑：HeadlessUpdater 10FPS 逻辑帧 + EventSink 事件流 + `runUntilFinish` 帧上限 + `fightEnd()`/`writeBack`）；`AnimResManager` 依赖 spine38，无头时 `initAnimResInfo` 空表全 assert → 用 `package.preload` 桩查 `animRes` 表建索引（伤害/命中只走数据表，可复现）；`LogSystem.enabled=false` 关 FightLog；同存档+`setRandomSeed(42)` 轨迹哈希一致（1851 帧 LOSE，4526 事件）。NPC 对手/主动技能命令流/UI-04 事件导出是后续增量。
- **回放/日志（CORE-07）**：`core/replay.py` 的 `RecordingNet`/`ReplayNet` 继承 `NetRuntime`，fixtures 在 `pc_client/fixtures/<seq>_<endpoint>.json`（6 条启动链）；`StartupChainRunner` 同一段 Lua 跑录制/回放（回放时 `request_sync/handshake/_do_request` 抛错，确保零网络调用）；`UndefinedGlobalGuard` 用 `_G.__index` 收集未定义全局；`pc_client/logs/` 运行期生成、已 gitignore。`probes/replay/run.py` 会自动拉起私服录制再停服断网回放。
- **经脉/神兵/拳脚/自创/领悟（MOD-03）**：经脉印记 `dukangyin` 与神兵特效都能在 `final_attr('atk')` 观测（神兵本体走 `_shenbingCache`→`RoleModule.getBuffAttr`，非普通背包实例）；神兵 84 条特效表、冲穴成功 state 1→2；拳脚 `FistFootSystem` 天赋字段/分支 id；自创 ZhaoCreator/SkillCreator 模板；领悟状态机 `ActiveZhaoMeditateSystem` 只在私服 `client_fz`（官方 APK 无），探针按配置表（境界 1..9/残页 657）+ 私服 6 端点契约核对；缺口见 `mod_meridian.lua`。
- **只读区**：`apk_decrypted/**`、`apk_official_decrypted/**`、`jhserver/**`（`pm.py submit` 会校验；跑私服只写 `boot_log.txt`/`session_key.txt`/`backups/` 等非 `.py/.sh/.bat`，不触指纹）。
- **提交被“越界”拦住**：说明你改了别的卡/shims 的文件。正确做法是让总头登记热修卡（参考 `CORE-00H/CORE-00I`）或扩权后重新 `claim`（CORE-04 就扩过 `30_helper.lua/loader.py/00_env.lua`）。

## 6. 文件地图（pc_client/）

```
core/loader.py       SHIM_ORDER + create_runtime()（装配唯一入口；默认 lua52，PC_LUA_RUNTIME=51 回退）
core/storage.py      Storage / open_runtime / lua_to_py / py_to_lua / norm_json
core/cc_runtime.py   CCRuntime(L)：tick/step/run_for/schedule/silent/listeners/stats
core/loop.py         MainLoop(L)：tick/step/run_for/run_until/drain、add_block/add_coroutine/add_async、
                     set_logic_loop/set_render_loop、count/pool_count/pending/stats/errors/reset、cc
core/net.py          NetRuntime(L)：_PC_NET 桥（submit/pop/cancel）、JMForLua 容器（JHHU02/FZJH02/FZJH03）、
                     register_keys/handshake/verify_signature/stats + 同步 request_sync（CORE-05）
core/boot.py         BootRuntime：Loader 32 全局注入 + 完整 User:loadRole + 网络握手/启动闸门/download_user_file_2（CORE-06）
core/replay.py       FixtureStore/RecordingNet/ReplayNet/StartupChainRunner/UndefinedGlobalGuard/ReplayLogger（CORE-07）
fixtures/            启动链录制 fixture（6 条 JSON + README；离线回放用）
core/fight_bridge.py 战斗系统桥（MOD-06 产物，可选）
shims/00_env.lua     环境基础（Lua5.2 垫片 / 常量 / extends / cocos functions / pairs __pairs / require .lua）
shims/10_cc.lua      cocos 无头运行时（CORE-02）
shims/20_third.lua   third 核心全局（CORE-03：rx/async/coroutine/encryptor/json/http/module/cache/Random/dotween…）
shims/30_helper.lua  原版 app.Helper（2176 行）+ P1~P4 无头补丁（CORE-04）
shims/40_storage.lua 存储双模式（CORE-01 已完成）
shims/50_net.lua     cc.XMLHttpRequest（主线程 pump）+ JMForLua（_PC_NET）+ DOMAIN=私服 + 全局 json + Net 辅助（CORE-05）
shims/60_bus.lua     原版 CoroutinePool/CoroutineStack/AsyncFunction 链 + MessageCenter + Game 钩子桩 +
                     MainControllLayer 桩 + socket.gettime + _PC_BUS（CORE-04）
probes/storage/run.py  probes/cc/run.py  probes/bus/run.py  probes/net/run.py  probes/third/run.py
probes/role/run.py     probes/skill/run.py  probes/ui/run.py  probes/boot/run.py  probes/fight/run.py
probes/replay/run.py   probes/meridian/run.py  已验收自检脚本
logs/                 运行期日志目录（CORE-07 ReplayLogger 写入；gitignore）
saves/               运行期存档目录（ignored：userdefault.json、luaTablePath/）
```

## 7. 看板与记录

- 任务板：`pm/board.json`（`pm.py status / ready / show <ID> / claim <ID> --agent <name> / submit / accept / reject / gate --full / daily`）。
- 进度卡：`pm/progress/<ID>.md`；决策记录：`pm/decisions/0001-framework.md`、`0002-lua52-runtime.md`；日报：`pm/daily/<date>.md`。
- 项目工作日志：`E:/PythonProject/.workbuddy/memory/2026-12-19.md`（追加）。
