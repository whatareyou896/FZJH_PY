# fzjh · Python 客户端重构 · 工作量估算与 Agent 分工（总头视图）

> 目标：把 `fzjh12.12.apk`（Cocos2d-x + Lua 客户端）重构为 **Windows 上可运行的 Python 客户端**（连本机私服 `127.0.0.1:7900`）。
> 估算基准：1 人日 = 1 名熟悉 Lua / Python 的工程师 1 个完整工作日（含自测）；
> 1 个 agent 会话日 ≈ 1 人日。**并发不减少人日，只压缩墙钟。**
> 机器可读任务板：`reports/agent_tasks.json`（初始 27 卡估算版；**实时状态以 `pm/board.json` 为准**）。
>
> **修订记录 · 2026-12-19 22:25**：MOD-04/05、UI-02/04 已验收，CORE-06H（boot 补 Observable）已 done；**done 22 卡 / 81.7 人日（55.7%，盘面 32 卡 / 146.7 人日）**：CORE-00..07 + CORE-06H + MOD-01/02/03/04/05/06 + UI-01/02/04 + DOC-01/02；无 review/claimed；**ready 6 张**（MOD-07、MOD-08、MOD-09、MOD-10、INT-02、INT-04）；M1 无头核心已齐（CORE-00..07 + MOD-01/02/04/05/06）；
> 补充 §0.1 进度快照、将运行时口径由 Lua 5.1 更正为 **Lua 5.2**、把 §4/§6 的流程与待办刷新为 `pm/` 框架 + 当前可派任务。

---

## 0. 结论先行（TL;DR）

| 口径 | 基础人日 | 含 30% 缓冲 | 说明 |
|---|---:|---:|---|
| **M0 已完成** | 2 | — | lupa 宿主 + require 链 + 常量 + 最小存档 → Role 属性链（9/9 手算校验） |
| **基座已完成（M0+，12-19）** | 81.7 | — | CORE-00..07 + CORE-06H + **MOD-01/02/03/04/05/06 + UI-01/02/04** + DOC-01/02：Lua 5.2 无头运行时、存档、cc、third、协程/Helper、网络四接口、启动/登录链、录制回放/夹具/日志、角色/装备/背包、武学/技能、经脉/神兵/拳脚/自创/领悟、任务、地图/挂机、无头 PvE 战斗、PyQt5 UI 框架 + 6 核心面板 + 战斗演出（明细见 §0.1） |
| **M1 无头核心** | 54.5 | **71** | 能 headless 登录私服，驱动 角色/物品/武学/任务/地图挂机/战斗 全套逻辑，无界面 |
| **M2 MVP 可玩 GUI** | 87 | **113** | M1 + PyQt5 13 个核心界面 + 战斗演出 + 联调 + 打包 exe（**推荐交付目标**） |
| **M3 全玩法覆盖** | 145 | **189** | 10 个玩法模型全绿 + 约 30 个界面 |
| **M4 全界面 1:1** | 175 | **228** | 60+ 界面全部复刻（仍非像素级，纯功能对齐） |
| **反例：逐行译成 Python** | — | **≈ 35–50 人年** | 1,032,525 行 Lua，且死路一条，**不做** |

**为什么不是 1.03M 行重写：** 打法是 **Python 宿主 + lupa 内嵌 Lua（已定稿：Lua 5.2 / `lupa.lua52`，见 §0.1 与 ADR-0002）直接跑原版模块**（已跑通属性链与网络四接口），
Python 只负责：引擎/框架 shim、HTTP 传输与加解密、本地存档、PyQt5 界面。真正要写的 Python 代码估计 **8,000–12,000 行**，
Lua 侧只写 shim 与探针（估计 **6,000–9,000 行**），**业务逻辑零翻译**。

**并行编制建议：8 个 agent**（1 主干 core + 5 玩法模块 + 2 UI），初版估算 M1 墙钟 ≈ 5–6 周，M2 ≈ 8–10 周
（实际 12-19 基座 16 人日已当天完成，多会话并行 + 原版直通后节奏快于初版，CORE-06 后可重估墙钟）。

### 0.1 进度快照（2026-12-19 22:25，唯一状态源 `pm/board.json`）

命令：`D:/software/python/python pm/pm.py status`（总览） / `ready`（可领） / `daily`（日报）

| 指标 | 数值 |
|---|---|
| 卡片总数 / 估算 | **32 张 / 146.7 人日**（新增 CORE-06H 热修 0.2、DOC-01/02 文档卡 0.6、CORE-00H/00I 热修 0.4）|
| 已完成（done）| **22 张 / 81.7 人日（55.7%）**：CORE-00、CORE-00H、CORE-00I、CORE-01..07、**CORE-06H**、MOD-01、MOD-02、MOD-03、**MOD-04（任务 4g）**、**MOD-05（地图/行动/挂机 7g）**、MOD-06、UI-01、**UI-02（核心界面组 A 8g）**、**UI-04（战斗演出 5g）**、DOC-01、DOC-02 |
| 待验收（review）| 无 |
| 在途（claimed）| 无 |
| 可立即领取（ready）| **6 张**：**MOD-07**（家园 3.5g）、**MOD-08**（比武/PVP 5g）、**MOD-09**（活动/商城/钱包/邮件 6g）、**MOD-10**（挑战/梦境/传承/师门 5g）、**INT-02**（回归测试套件 2g）、INT-04（资源解包 2g，可选）|
| 未开始（todo）| 其余 10 张 / 65.0 人日（6 张 ready + UI-03 等 MOD-09、UI-05 等 M3、INT-01 等 UI-03、INT-03 等 M2）|
| 关键路径位置 | **M1 无头核心已齐**（CORE-00..07 + CORE-06H + MOD-01/02/04/05/06）；UI-01/02/04 已落地；下一步 = **MOD-09 → UI-03 → INT-01**（M2 闭环），并行 MOD-07/08/10 + INT-02/INT-04 |

**已完成基座/模块/UI 的实际产出（每项都有一条退出码 0 的复跑命令）**：

| 卡 | 交付 | 自检命令 |
|---|---|---|
| CORE-00/00H/00I | 7 层 `shims/00~60.lua` + `core/loader.py`（`SHIM_ORDER`）；`pairs` 认 `__pairs`；`require` 兼容 `.lua` | `pc_client/core/loader.py`（14/14）|
| CORE-01 | 真实存档：原版 `app.DataBase` + `md5`/`tableToString` + `JMForLua`(JHHU02) + zip 导入导出 | `pc_client/probes/storage/run.py`（PASS，父子进程往返）|
| CORE-02 | `10_cc.lua` 无头 cc（调度器/哑对象树/静默开关/未知符号 stub）+ `core/cc_runtime.py` | `pc_client/probes/cc/run.py`（41/41）|
| CORE-03 | `20_third.lua`：rx/async/coroutine/encryptor/json/http/module/cache/Random/dotween/tableProxy 等直通原版 | `pc_client/probes/third/run.py`（PASS）|
| CORE-04 | 运行时切 **Lua 5.2** + `00_env` 5.1 垫片（ADR-0002）；`30_helper.lua` 并入原版 `app.Helper` 2176 行；`60_bus.lua` 原版协程池/阻塞栈/MessageCenter/scheduler/Game 钩子；`core/loop.py` MainLoop | `pc_client/probes/bus/run.py`（67/67）、`core/loop.py`（PASS）|
| CORE-05 | `core/net.py` + `50_net.lua`：`cc.XMLHttpRequest` 线程池 + 主线程回调 pump、`JMForLua`（JHHU02/FZJH03 会话钥）、响应 `time/nonce/signature` 校验、`exchange_publickey` 握手；`DOMAIN=http://127.0.0.1:7900/api/v5/` | `pc_client/probes/net/run.py`（47/47；自动拉起私服 7900）|
| CORE-06 | `core/boot.py` `BootRuntime`：原版 Loader 顺序注入 32 全局 + 完整 `User:loadRole`；网络启动链（自动拉起私服 7900 → 握手 → get_token/get_time/getWebConfig/get_partition_list2 → download_user_file_2）；3 处 shim 落地 + 6 条缺口合并；`reports/shim_gaps.md` | `pc_client/probes/boot/run.py`（13 项 PASS；atk=533.741948/lv=50，3 次一致）|
| CORE-06H | `core/boot.py` `load_loader_globals` 补 `Observable`（Loader.lua:256）；`probes/task/run.py` 去掉本地兜底并加 boot 注入断言 | `pc_client/probes/boot/run.py`（13）、`probes/task/run.py`（34）|
| CORE-07 | `core/replay.py`：`FixtureStore`/`RecordingNet`/`ReplayNet`/`StartupChainRunner`（同一段 Lua 录制/回放启动链）、`UndefinedGlobalGuard`、`ReplayLogger`；fixtures 6 条；回放零网络调用 | `pc_client/probes/replay/run.py`（25 项 PASS）|
| MOD-01 | `probes/role/run.py`：装备穿/卸剑 → `getCurrTypeByWeapon` 剑/拳切换 + `final_attr("atk")` 对拍；物品增删/堆叠/容量 8 例 | `pc_client/probes/role/run.py`（PASS）|
| MOD-02 | `probes/skill/run.py`：经验曲线 8+8、准备位 6 类/清位/依赖、等级上限联动、突破材料扣减与写回、自创入口 | `pc_client/probes/skill/run.py`（18 项 PASS）|
| MOD-03 | `probes/meridian/run.py`：经脉冲穴 + `dukangyin` 进 `final_attr('atk')`；神兵 84 特效/ATK 公式/`_shenbingCache` 进 `final_attr`；拳脚天赋；自创 ZhaoCreator/SkillCreator；领悟境界表/残页/私服 6 端点契约 | `pc_client/probes/meridian/run.py`（34 项 PASS）|
| MOD-04 | `probes/task/run.py`：主线 task16 接取→refreshTasks→submitTask（奖励入货币/入包）；师门 TeacherTask 接/交；TeacherBuildSystem info/start/finish；日常 Task2 挂机；存档回写一致 | `pc_client/probes/task/run.py`（34 项 PASS）|
| MOD-05 | `probes/map/run.py`：`fb01` 45 房间；getStep 1/2、条件索引 0→1；行动力扣减；挂机 60s/120s 产出结算；MapRole 房间状态 | `pc_client/probes/map/run.py`（23 项 PASS）|
| MOD-06 | `probes/fight/run.py` + `headless_fight.lua`：无头 PvE（HeadlessUpdater 10FPS、EventSink 4526 事件、AnimResManager 无头桩）；公式对拍 7/7、seed=42 1851 帧 LOSE、同种子轨迹哈希一致、qi 写回 | `pc_client/probes/fight/run.py`（PASS）|
| UI-01 | `core/ui_bridge.py` + `pc_client/ui/`（主题/主窗口/面板栈/控件/demo） | `pc_client/probes/ui/run.py`（32 项 PASS）|
| UI-02 | `ui/panels/` 6 面板（Login/MainHUD/Attr/Bag/Skill/Meridian），数据经 RoleHandle/原版 API，加点落盘持久化 | `pc_client/probes/ui/run.py --panels A`（26 项 PASS）|
| UI-04 | `ui/fight_view.py` + `ui/fight_panel.py` + `probes/ui/fight_demo.py`；消费 MOD-06 逐帧 snapshot（弃事件对象），后台线程 + UiBridge 主线程、1x/2x/跳过/自动，3 场不崩 | `pc_client/probes/ui/fight_demo.py`（24 项 PASS）|
---

## 1. 体量盘点（口径：`apk_official_decrypted/assets`，4292 Lua / 1,032,525 行）

| 层 | 目录 | 文件 | 行数 | 在 Python 客户端里的处置 |
|---|---|---:|---:|---|
| 玩法模型 | `src/app/models` | 827 | 243,157 | **原样复用**（lupa），只补 shim |
| 战斗系统 | `src/app/FightSystem` | 620 | 82,850 | **原样复用**，UI 事件用 pyqt 回调 |
| 表现层(presenter) | `src/app/presenters` | 270 | 49,561 | **原样复用**，输出数据给 PyQt |
| 网络基础设施 | `src/app/extends` | 52 | 19,294 | 其中 `HttpManager.lua` 5,425 行 / **676 个接口** 原样复用；底层 `cc.XMLHttpRequest` 由 Python 实现 |
| 视图胶水 | `src/app/views` | 770 | 214,070 | **整体抛弃**（layer 542/172,213、ui 217/38,872、base 5/2,261）→ 用 PyQt 重写 13 个核心界面 |
| 控制器/根文件 | `controllers` + `src/app/*.lua` + `src/*.lua` | 13 | ~5,100 | 复用（`DataBase` `Helper` `MyApp` `MessageCenter` 等） |
| 界面脚本 | `res/Layer` | 569 | 354,940 | **抛弃**（≈95 个界面/弹窗的 Cocos 布局代码） |
| 数据表+UI脚本 | `res/script` | 1,056 | 43,757 | 数据表（约 1,093 张）**保留为数据源**，走 `fz_luatable` / `TableProxy` |
| 引擎绑定 | `src/cocos` | 61 | 12,146 | 只保留 `cocos2d/functions.lua` 等纯函数；其余 shim |
| 三方库 | `src/third` | 49 | 7,140 | rx(2,318) async encryptor json TableToString http 等 → shim 或直通 |
| — | `src/packages` | 3 | 159 | 保留 |
| **合计** | | **4,292** | **1,032,525** | |

其它关键面：
- **Cocos API 面**：全量代码引用 `cc./ccui./ccexp./display./device.` 共 **1,169 个不同符号**；头部 20 个占 ~80%（`ccui.LayoutComponent` 13,199 次、`ccui.Text` 5,762、`ccui.ImageView` 2,693、`ccui.Layout` 2,038、`ccui.Button` 1,593、`cc.p` 1,311、`cc.Node` 646…）。→ 无头 shim 只需覆盖 ~150 个符号。
- **网络**：客户端全部 HTTP，统一走 `third/http/Request.lua` → `cc.XMLHttpRequest:new()`；只需在 Python 实现这一个 XHR 类即可驱动 676 个接口。
- **服务端已就绪**：`jhserver/fz_api` 47 模块 / 58,192 行 / ~688 端点，**不在本项目范围内**，客户端只要说同一套协议。
- **存档是客户端权威**：`upload_user_file_3/<uType>/<cheatType>` 只上传 `userAttr`（服务端做净化/迁移/钱包投影），本地 `DataBase:setData("RoleData", ...)` 落盘。
- **环境已确认**（`D:/software/python/python`）：lupa 2.9（运行时用内置 **lua52**，见 §0.1/ADR-0002）、PyQt5 5.15、requests 2.32、Pillow 10.4、cryptography 43、aiohttp、yaml。**缺 PyInstaller**（需联网 pip，或改用 embeddable Python 目录分发）。

---

## 2. 工作分解（WBS）与估算

图例：**人日** 为基础值；`‖` 表示可与其他同层工作包并发；**owner** 指文件所有权归属（见 §4）。

### A. 基座层（主干 core agent 独占，串行关键路径）

| 编号 | 工作包 | 范围/依据 | 交付物 | 验收标准 | 人日 | 依赖 |
|---|---|---|---|---|---:|---|
| **CORE-00** ✅ | 拆分 `bootstrap.lua` 为 `shims/*.lua` + 注册表 | 现 222 行 bootstrap 已膨胀 | `pc_client/shims/{00_env,10_cc,20_third,30_helper,40_storage,50_net,60_bus}.lua` + `core/loader.py`；旧入口兼容 | `role_host.py` 仍 9/9 通过 | 0.5 | — |
| **CORE-01** ✅ | 存档持久化 / `DataBase` 真实化 | `DataBase.lua`(288) `User.lua`(555) `JMForLua` `cc.UserDefault` `luaTableEncode/Decode` `tableToString` | `shims/40_storage.lua` + `core/storage.py`；JSON 文件落盘（`saves/<userid>.json`）；兼容导入 `fzjh_save_*.zip` | `User:save()`→`User:load()`→`loadRole()` 往返字段全等；能读出 `fzjh12.12.apk` 自带真实存档 | 2 | CORE-00 |
| **CORE-02** ✅ | `cc.*` 无头核心桩 + 调度器 | 1,169 符号中 ~150 个常用；`Director/Scheduler/Node/Layer/Scene/display/FileUtils/audio/KeyCode/枚举`；节点树为哑对象（可注册监听、不渲染） | `shims/10_cc.lua` + `core/cc_runtime.py`（主循环 tick、schedule/unschedule、`performWithDelay`、`cc.exports=_G`） | 任意 `models/*.lua` 可 require 不报错；`schedule` 回调按帧触发；**UI 静默开关**（节点创建/动画全 no-op 且可挂监听） | 4 | CORE-00 |
| **CORE-03** ✅ | `third.*` 库 shim | rx 2,318 / json 388 / TableToString 374 / http 350 / module / async / coroutine / encryptor / cache / Random / inherit / dotween(空桩) / tableProxy(恒等已做) | `shims/20_third.lua` | `rx` 能建流并在 tick 上派发（或整体退化直通）；`json.encode/decode` 与 Python json 对拍 20 例 | 2.5 | CORE-00 |
| **CORE-04** ✅ | 事件/协程底座 | `MessageCenter` `MainCoroutinePool`（真实调度）`Game:addBlockAsyncFunc` `scheduler.lua` `Helper:*` 缺口 | `shims/60_bus.lua` + `core/loop.py`；**支持 `while not done do coroutine.yield() end` 语义**（Http.lua/BaseHttp 全靠它） | 3 层嵌套 yield + 重试协程能跑完；`Helper:tableCover/getOnlyId/getRange` 等补齐有单测 | 2.5 | CORE-02 |
| **CORE-05** ✅ | 网络传输 + 加解密 + 签名 | `third/http/Request.lua`→`cc.XMLHttpRequest`；`BaseHttp.lua`(420) `Http.lua`(274) `HttpManager.lua`(5,425/676 接口)；`fz_crypto.py`（JHHU02 / FZJH03 会话钥） | `shims/50_net.lua` + `core/net.py`：XHR 线程池 + 主线程回调派发；`JMForLua:encrypt/decrypt`；响应头 `time/nonce/signature` 校验；`exchange_publickey` 握手 | 对 `127.0.0.1:7900` 打通 `get_time`、`exchange_publickey`、`getWebConfig`、`create_account` 4 个接口；解密后 JSON 与私服日志一致 | 3.5 | CORE-04 |
| **CORE-06** ✅ | 启动/登录链打通（headless） | `config.lua`→`MyApp:run`→`MainLayer/ControllLayer`→ 启动闸门（checkUpdate/getMd5List/getWebConfig/get_partition_list2/get_token）→`download_user_file_2`→`User:loadRole`→主界面 | `core/boot.py` 一条命令跑完进游戏；输出当前角色摘要 | 从空目录启动 → 拿档 → Role 对象 → `final_attr('atk')` 与 M0 默认存档量级一致；复跑 3 次无随机崩 | 5 | CORE-01,02,03,04,05 |
| **CORE-07** ✅ | 日志 / 异常 / 录制回放 | `MainLogSystem` `LogSystem` `WaterMap` 等 | `core/replay.py`：把私服响应录成 fixture，单测可离线跑；未实现 shim 的统一告警清单 | 全程 0 个"未定义全局"崩溃；未覆盖 shim 自动汇总成 `reports/shim_gaps.md` | 1.5 | CORE-06 |

**A 小计：21.5 人日**（区间 18–26）

### B. 玩法模型层（5 个模块 agent 并行；每个只需交"headless 可跑 + 断言"）

> 通用验收模板：① 该模块能在 headless 下 `create/init` 不报错；② 至少 5 条核心 API 有对拍断言（输入→输出）；
> ③ 该模块自己的 shim 缺口写到 `pc_client/shims/requests/<module>.lua` 交 core 合并，**不直接改公共 shim**；
> ④ 探针脚本放 `pc_client/probes/<module>/`。**行数只是规模，工作量主要在"init 尾巴拉 UI"的解耦。**

| 编号 | 工作包 | 主要范围（行数） | 交付物 | 验收要点 | 人日 | 依赖 |
|---|---|---|---|---|---:|---|
| **MOD-01** ✅ | 角色/装备/背包/物品 | `models/role` 26.9k(124) + `models/item` 3.1k + `models/bag` + `role/item` 3.8k | `probes/role/`；装备穿脱→`getCurrTypeByWeapon` 切剑/刀法；背包增删/堆叠/容量 | 默认档+穿一把剑后 `atk` 重算与原版一致；物品字典 8 例；**M0 已有 30% 基础** | 5 | CORE-02,04 |
| **MOD-02** ✅ | 武学/技能 | `models/skill` 11.6k(51) + `presenters/Skill` 5.9k(39) + 突破/准备/练功 `ActiveSkillPrepare` `SkillBreakThrough` | 技能升级/经验/准备/运功/突破/自创入口探针 | 技能经验曲线 3 例、准备位切换 2 例、突破材料扣减 1 例 | 4.5 | CORE-02,04 |
| **MOD-03** ✅ | 经脉/神兵/拳脚/自创武学/领悟 | `models/Meridian` 7.5k(60) `ShenBing` 6.1k(15) `SelfCreatedSkillSystem` 5.1k(24) `FistFootSystem` 2.3k(11) `presenters/Meridian` 3.1k `presenters/selfCreatedSkill` 4.1k `insight` | 经脉加点/冲穴；神兵打造与属性加成；自创武学招式表；拳脚天赋 | 各系统 3 条断言；属性加成反映到 `getFinalAttr`（经脉/神兵是否进 buff 链要探明） | 7 | CORE-02,04 + MOD-01 |
| **MOD-04** ✅ | 任务 | `models/task` 13.9k(31) + `models/Task2` 2.9k(16) + `presenters/Tasks` 1.1k + `TeacherBuildSystem` | 主线/支线/师门/日常任务：接取→条件→奖励→刷新 | 接 1 个主线并推进 1 步、师门任务领/交各 1 例；任务存档字段回写正确 | 4 | CORE-02,04 + MOD-01 |
| **MOD-05** ✅ | 地图/行动/移动/挂机 | `models/map` 33.0k(58) + `models/Action` 13.0k(45) + `presenters/Map/MapRole` 3.2k | 地图节点/移动/条件/结果；挂机计时与产出；`MapRole` 队伍与状态 | 从 A 点走到 B 点（走原版条件表）；挂机 60s 产出结算 1 例；行动力扣减 | 7 | CORE-02,04 + MOD-01 |
| **MOD-06** ✅ | **战斗系统**（最大单体） | `FightSystem` 82.9k(620) + `models/fight` 16.5k(37) + `Buff` 2.2k(19) + `FightFormula.lua` 1,485 行 | `probes/fight/`：`FightRunner:newRun()` → `BattleSystem` → 回合驱动 → 结算；`setRandomSeed` 固定种子复现；`FightRole.Veiws/UICtrl` 用哑对象绕过 | 同一存档+同种子打 3 场，逐回合伤害/血量与手算或录制的原版结果一致；不依赖任何真实 UI 事件；PvE 结算写回 `Role` | 12.5 | CORE-02,04 + MOD-01,02 |
| **MOD-07** | 家园 | `HomelandModel` 17.1k(36) + `homeland_*` 协议 | 地皮/家具/仆人/门客/管家/生活产出 | 买地、摆一件家具、派一个仆人各 1 例 | 3.5 | CORE-02,04,05 |
| **MOD-08** | 比武/PVP/论剑 | `models/pvp1` 21.3k(12) + `models/BiWu` 2k + `biwu.py` 服务端契约 | 离线模式（`_force_offline_pvp`）下的比武流程；`report_fight_result2` 上报；回放 `ReplayBattle` | 离线跑一轮挑战→上报→领奖；不拨官方 119.23.215.99:9529 | 5 | CORE-05 + MOD-06 |
| **MOD-09** | 活动/商城/钱包/邮件 | `presenters/Activity` 10.2k(42) + `models/Store` 4.7k `Activities` `Anniversary/SpringFestival` + `MailBox` `reward` | 商店买卖、钱包货币、签到/月卡/十载、邮件领附件 | 买一件物品货币扣减与背包入库；领一封邮件；签到领奖 1 例 | 6 | CORE-05 + MOD-01 |
| **MOD-10** | 挑战地图/梦境/传承/师门/杂项 | `ChallengeMap` 6.1k(27) `DreamWorldModel` 5.9k(24) `inherit` `TeacherBuild` `Exam` `recordAndLearn` `OfflineProfit` `ChallengeMap presenters` | 挑战关卡推进、梦境层数、传承/转生档案字段、师门建设 | 各 2 例断言；挑战地图至少跑通 1 关 | 5 | CORE-05 + MOD-01,06 |

**B 小计：59.5 人日**（区间 50–70）；其中 **M1 需要的是 MOD-01/02/04/05/06 = 33 人日**。

### C. UI 层（PyQt5 原生重写，不与原版 Lua 视图复用）

| 编号 | 工作包 | 内容 | 交付物 | 验收要点 | 人日 | 依赖 |
|---|---|---|---|---|---:|---|
| **UI-01** ✅ | UI 框架/主题/控件/桥 | 主窗口+面板栈；通用控件：列表/背包格子/属性条/富文本/滚动/Tab/弹窗队列/提示/二次确认；`LuaPresenter` 桥（Lua 回调 → Qt 信号，主线程派发，防重入） | `pc_client/ui/` 骨架 + `core/ui_bridge.py` | 跨线程回调 100 次不崩不卡；关窗口能优雅退出；一次 `set_attr` 后界面字段刷新 | 6 | CORE-04 |
| **UI-02** ✅ | 核心界面组 A（6 个） | 登录/建角/选档、主界面 HUD（资源/时间/入口）、角色属性（`final_attr` 全字段+加点）、背包装备（格子+穿脱+详情）、武学（技能树/准备/升级）、经脉 | `pc_client/ui/panels/*.py` | 每个面板数据来自原版模型、操作写回能持久化；属性面板与 `role_host` 输出一致 | 8 | UI-01 + MOD-01,02,03 |
| **UI-03** | 核心界面组 B（7 个） | 任务列表/追踪、地图/挂机（节点图+行动+挂机计时）、商店、活动/签到、设置/存档（导入导出 zip）、邮件、通用弹窗 | 同上 | 任务可接可交、挂机按钮能真实推进计时、存档 zip 能导出再导入 | 8 | UI-01 + MOD-04,05,09 |
| **UI-04** ✅ | 战斗演出 | 读 `FightSystem` 回合事件 → 血条/内力条/招式名/飘字/回合节奏；加速/跳过/自动；与 `FightRunner` 解耦（事件总线） | `pc_client/ui/fight_view.py` | 同一场战斗：演出层不阻塞逻辑线程；"跳过"直接出结果；3 场演出不崩 | 5 | MOD-06 + UI-01 |
| **UI-05** | 长尾界面（可选，M3/M4） | 剩余 ~40–50 个界面：神兵/自创/家园/梦境/比武/师门/图鉴/挑战/科举/赌坊/象棋/论剑…按 `res/Layer` 分组，每屏 0.5–1.5 人日 | 每屏一个 panel 文件 | 能打开、能读数据、核心按钮生效 | 30–60 | M3 起排，按优先级切块 |

**C 小计（M2 范围 = UI-01..04）：27 人日**（区间 22–32）；**UI-05 另计 30–60**。

### D. 集成 / 测试 / 打包

| 编号 | 工作包 | 内容 | 人日 | 依赖 |
|---|---|---|---:|---|
| **INT-01** | 端到端联调 | 私服 7900 + 客户端全链路：登录→进主界面→操作→`upload_user_file_3` 回传→重启再进；存档 zip 导入导出 | 2 | M1+M2 界面 |
| **INT-02** | 回归测试套件 | 一条命令跑：公式 23 例、属性 9 例、战斗固定种子 3 场、任务/背包/商店各若干；失败即退出码非 0 | 2 | 各 MOD |
| **INT-03** | 打包发布 | `PyInstaller`（当前未装，需 pip）或 embeddable Python 目录分发；带 lupa/lua51 DLL、Lua 源码树、字体、Qt 插件裁剪；启动 < 5s | 1.5 | M2 |
| **INT-04** | 资源解包（可选） | 从 `apk_decrypted/assets/res` 提 PNG/MP3/武学图标；Pillow 缩放；无资源时纯文本主题可 0 成本 | 2 | — |

**D 小计：5.5（+2 可选）人日**。

---

## 3. 里程碑汇总与关键路径

```
M1 无头核心   = A(21.5) + MOD-01(5) + MOD-02(4.5) + MOD-04(4) + MOD-05(7) + MOD-06(12.5)            = 54.5 → 含缓冲 71
M2 MVP GUI    = M1(54.5) + UI-01..04(27) + INT-01..03(5.5)                                          = 87   → 含缓冲 113
M3 全玩法     = M2(87) + MOD-03/07/08/09/10(28) + UI-05 约一半(30) + INT-04(2)                       = 145  → 含缓冲 189
M4 全界面     = M3(145) + UI-05 余下(30)                                                            = 175  → 含缓冲 228
```

**关键路径（串行、不可压缩）**：
`CORE-00(0.5) → CORE-02(4) → CORE-04(2.5) → CORE-05(3.5) → CORE-06(5) → MOD-06(12.5) → UI-04(5) → INT-01(2)`
≈ **34.5 人日**（不含与 CORE 并行的 MOD-01/02 前置 4.5 与 UI-01 6 的交叉）→ 完整 M2 关键路径约 **45–50 人日**。

**并发换算**（8 agent 并行，串行路径 ≈ 45–50 人日；加协调/返工 15%）：
- M1 墙钟 ≈ **5–6 周**（8–10 个 agent 并发，先 5 路 shim 再 5 路模块）
- M2 墙钟 ≈ **8–10 周**（追加 2 路 UI）

**最大并行度上限 = 8**（再多会在 CORE 汇合点堵车，且 shim 合并成本上升）。

---

## 4. 并行派活规则（避免 agent 互相踩文件）

> **2026-12-19 实际落地**：所有权、进度、验收已由 `pm/` 框架机器化执行（`D:/software/python/python pm/pm.py claim/submit/accept/gate/daily`，见 `pm/README.md`、`pm/HANDOFF.md`）。
> 唯一状态源 `pm/board.json`；每卡 `owned_paths` + `verify`；`submit` 自动跑 verify + 越界扫描 + 只读区指纹；进度卡在 `pm/progress/<ID>.md`；初始估算快照保留在 `reports/agent_tasks.json`。
> 下表保留原则性约定（仍然有效）。

**目录所有权（硬约束，写进每个 agent 的 prompt）**

| 路径 | 归属 | 规则 |
|---|---|---|
| `pc_client/core/**`、`pc_client/shims/*.lua`（公共层） | **仅 core agent** | 其他 agent 只读；发现缺口写到 `pc_client/shims/requests/<module>.lua`（自己的文件） |
| `pc_client/shims/requests/<module>.lua`、`pc_client/probes/<module>/**` | 对应模块 agent 独占 | 一个模块一个目录，互不重叠 |
| `pc_client/ui/panels/<screen>.py` | 对应 UI agent 独占 | `ui/` 公共骨架由 UI-01 完成后冻结 |
| `pm/progress/<id>.md` | 每个 agent 自己的进度卡 | 完成即写：做了什么/验收命令/未决 shim 缺口 |
| `apk_official_decrypted/**`、`apk_decrypted/**`、`jhserver/**`、`reports/*.md`（已有报告） | **只读** | 任何 agent 不得修改原版解密产物与私服（`pm.py submit` 校验指纹） |

**每个 agent 的交付物三件套**：① 代码（限定目录内）；② 一条可复跑的自检命令（退出码 0 = 通过）；③ `pm/progress/<id>.md`（≤30 行）。

**汇合点（core agent 负责）**：`pm.py shims` 看 pending 请求 → 合并进公共 shim → `pm.py shim-done <mod>`；里程碑前 `pm.py gate --full`（重跑 review 卡 verify + 只读区指纹）。

**派活顺序（波次）**

| 波次 | 并发 agent | 任务 |
|---|---|---|
| W0（0.5d，串行） | core | CORE-00 拆 bootstrap → 定所有权契 |
| W1（并行 5 路） | core + 2 模块 + 2 辅助 | CORE-01 / CORE-02 / CORE-03 / CORE-04（同一 owner 串行做，约 11.5d）；同时 MOD-01、MOD-02 先写探针（不等网络） |
| W2（并行收口） | core | CORE-05 → CORE-06 → CORE-07；MOD-01/02 补断言 |
| W3（并行 4 路） | 4 模块 agent | MOD-04、MOD-05、MOD-06、MOD-03（MOD-03 依赖 MOD-01 可稍后） |
| W4（并行 3 路） | 2 UI + 1 模块 | UI-01、UI-02、UI-03、MOD-09；**此时 M1 达成** |
| W5（并行 3 路） | UI + 模块 | UI-04、MOD-07/08/10、INT-01/02 → **M2 达成** |
| W6+ | 任意 | UI-05 长尾按屏切块、INT-03 打包、INT-04 资源 |

---

## 5. 主要风险与对冲（按影响排序）

| # | 风险 | 影响 | 对冲 | 估算影响 |
|---|---|---|---|---|
| R1 | **模型 init 尾部拉 UI**（`Role:init` 已见 4 处：挂机/炼气/边框/突破；`presenter` 大量直调 Layer 单例） | 模块 agent 反复卡住，返工 | CORE-02 的"UI 静默开关" + `Layer:create()` 返回记录型哑对象；模块探针用 `pcall` 逐段定位 | +15–20%（已含缓冲） |
| R2 | `MainCoroutinePool` / `while yield` 调度语义不对 | 所有 HTTP 回调挂死 | CORE-04 单独立项、先写 3 个协程用例再上业务 | 已单列 2.5d |
| R3 | 会话密钥 `FZJH03` / 签名头 `time/nonce/signature` 对不上 | 全线 401/解密失败 | `jhserver/fz_crypto.py` + `BaseHttp:getNouceAndSig` 双向对拍；先用 `get_time` 单点打通 | CORE-05 内已含 |
| R4 | 676 接口里私服未覆盖的（~688 端点覆盖率未知） | 某些界面报错 | CORE-07 录制回放 + 统一"接口降级桩"（返回空数据并记日志，不崩） | 低 |
| R5 | 存档字段漂移（`m_volume` `_flags` `nextRole` 等） | 导入真实档失败 | CORE-01 验收强制用 APK 自带存档；字段白名单从 `role_data.py BRIEF_KEYS` 取 | 低 |
| R6 | 战斗随机数不可复现 | 无法对拍 | `FightUtil.setRandomSeed(GetTime())` 固定种子 + 3 场基线快照 | 已在 MOD-06 验收 |
| R7 | **PyInstaller 未安装** | 打包卡壳 | 先 `pip install pyinstaller`（需联网）；离线则 `python -m zipapp` + embeddable 目录分发 | 0.5d |
| R8 | UI 工作量被低估（每屏的交互态、提示、红点、动效） | M2/M3 拖期 | MVP 只承诺 13 屏 + 文本/按钮级交互；动效不做；UI-05 明确列为可选 | 见 C 区间 |

---

## 6. 当前调度清单（2026-12-19 22:25 刷新）

**当前位置**：**done 22 张 / 81.7 人日（55.7%，盘面 32 卡 / 146.7 人日）**；无 review、无 claimed；
**ready 6 张 = MOD-07（3.5g）、MOD-08（5g）、MOD-09（6g）、MOD-10（5g）、INT-02（2g）、INT-04（2g，可选）**；
todo 还剩 10 张 / 65.0 人日（UI-03 等 MOD-09；UI-05/INT-01/INT-03 等后续）。**M1 无头核心已齐**（CORE-00..07 + MOD-01/02/04/05/06）。

1. **立即派发（建议并行）**：**MOD-09**（活动/商城/钱包/邮件 6g，owner `mod-09`；**优先**——它解锁 UI-03 最后依赖）、**MOD-07**（家园 3.5g，owner `mod-07`）、**MOD-08**（比武/PVP 5g，owner `mod-08`）、**MOD-10**（挑战/梦境/传承/师门 5g，owner `mod-10`）、**INT-02**（回归测试套件 2g，owner `int-02`：把现有 10+ 探针合成一条 `run_tests` 命令）、INT-04（资源解包 2g，可选）。
2. **未决 shim（`pm.py shims` 3 PENDING）**：`mod_fight.lua`（AnimResManager spine38 无头桩）、`mod_meridian.lua`（`Audio/PopText/XingZhenEffects` 静默层；`Record` 写档链 `DataBase:getLuaTable/setLuaTable`+`HttpManagerEx`；`ShenBingEffct` 已由 boot 覆盖）、`mod_task.lua`（仅剩 **`PopText` 被 `Definition.lua:666` 覆盖成 UI 版**→`Resource` 缺 `Layer/PartUI/PartUI.lua`；建议 10_cc 静默层/boot 重设）。`mod_map.lua` 已 closed；`mod_role`/`mod_skill` done。非 shim 记录：`getStep` 死循环 / `getRewards` 首次 nil / `WEB_TIME=0` 需 SetTime / 领悟状态机只在 `client_fz` / EventSink `doViewEvent` 需真实 uiNode（UI-04 改用 snapshot）。
3. **UI 后续**：UI-03（核心界面组 B 7 面板，owner `ui-03`，已补 `probes/ui/run.py` 写权限）等 MOD-09 落地后 ready；UI-05 长尾按屏切块后置（M3）；INT-01 等 UI-03；INT-03 打包（PyInstaller 未装）。
4. **流程不变**：每卡 `claim → 干活 + 自检 → 写 pm/progress/<ID>.md → submit`；总头 `accept/reject`；日终 `pm.py daily`；里程碑 `pm.py gate --full`。
   验收永远一条命令：`D:/software/python/python pc_client/probes/<area>/run.py` → 退出码 0。**新对话用不同 `--agent` 名**（mod-07 / mod-08 / mod-09 / mod-10 / int-02）。

> 实时看板：`pm/board.json`（`pm.py status/ready`）；初始机器可读版：`reports/agent_tasks.json`（27 卡）；交接文档：`pm/HANDOFF.md`。
