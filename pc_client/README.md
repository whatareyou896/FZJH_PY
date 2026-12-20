# pc_client · Python 宿主 + 原版 Lua 逻辑（headless 客户端）

> 目标：验证并实现"用 Python 跑原版游戏逻辑"——**不重写 Lua**，用 lupa 内嵌 **Lua 5.2** 直接执行解密的原版模块（Lua 5.1 专有 API 由 `shims/00_env.lua` 第 0 节垫片补齐；`PC_LUA_RUNTIME=51` 可回退对照，见 `pm/decisions/0002-lua52-runtime.md`）。
>
> 文档快照：2026-12-20 08:50。框架/看板/坑清单以 `pm/HANDOFF.md`、`pm/README.md`、`pm/board.json` 为准；本文件只描述 `pc_client/` 的当前形态。

## 状态总览

| 层 | 状态 | 内容 |
|---|---|---|
| 基座 CORE-00..04 | ✅ done | `core/loader.py`（Lua 5.2 装配 **7 个公共 shim + 14 关键全局**）、真实存档 `core/storage.py`、cc 无头运行时 `core/cc_runtime.py` + `10_cc.lua`、third `20_third.lua`、原版 Helper `30_helper.lua`、协程/事件底座 `60_bus.lua` + `core/loop.py` |
| 网络 CORE-05 | ✅ done | `core/net.py` + `50_net.lua`：`cc.XMLHttpRequest` 线程池 + 主线程 pump + JMForLua `JHHU02/FZJH03` + 响应签名校验 + `exchange_publickey` 会话钥；`DOMAIN=http://127.0.0.1:7900/api/v5/`、`PC_NET_ROOT=http://127.0.0.1:7900/`；`probes/net/run.py` 47 项 |
| 启动 CORE-06 / 06H | ✅ done | `core/boot.py` `BootRuntime`：按原版 `Loader.lua` 顺序注入 **32 个全局** → 完整 `User:loadRole`（`Role:init` 全量，不再裁剪）→ 自动拉起私服 7900 → 握手 → `get_token/get_time/getWebConfig/get_partition_list2/download_user_file_2`；CORE-06H 在 loadBase 段补 `Observable`；`probes/boot/run.py` 13 项 |
| 回放 CORE-07 | ✅ done | `core/replay.py`：`FixtureStore` / `RecordingNet` / `ReplayNet` / `StartupChainRunner` / `UndefinedGlobalGuard` / `ReplayLogger`；`fixtures/` 6 条启动链录制；`probes/replay/run.py` 25 项（录制 → 停服断网回放同 Role） |
| 模块层 MOD-01..10 | ✅ done | 见下表，全部 headless 自检 PASS（官方解剖资产 `apk_official_decrypted/assets` 为主） |
| UI 层 | UI-01/02/04 ✅；UI-03 在途 | UI-01：`ui/main_window.py`（暗色 QSS）、`ui/theme.py`、`ui/widgets/`（虚拟列表/背包格/属性条/富文本/Toast/自绘弹窗队列/BindManager）、`core/ui_bridge.py`（UI 线程派发），`probes/ui/run.py` 32 项；UI-02：`ui/panels/` 6 核心面板（Login/MainHUD/Attr/Bag/Skill/Meridian），`probes/ui/run.py --panels A` 26 项；UI-04：`ui/fight_view.py` + `ui/fight_panel.py` + `probes/ui/fight_demo.py` 24 项；**UI-03**（核心界面组 B，7 面板）claimed 进行中 |
| 回归 INT-02 / INT-02H | ✅ 20 项；23 项待验收 | `run_tests.py` 一条命令串行全量自检（含状态保护/私服残留清理/fixture 还原，写 `tests/test_report.md`）；INT-02 基线 20 项；**INT-02H**（review）补入 `biwu` / `challenge` / `activity` → **全量 23 项**，报告 23/23 PASS |

### 模块探针（MOD-01..10）

| 卡 | 内容 | 探针 | 断言 / 说明 |
|---|---|---|---|
| MOD-01 | 角色 / 装备 / 背包 / 物品 | `probes/role/run.py` | 装备/属性 6 项 + 物品增删 8 例（`RoleHost` + 原版公式对拍） |
| MOD-02 | 武学 / 技能 | `probes/skill/run.py` | 18 项（经验曲线、准备位、突破材料、自创武学入口） |
| MOD-03 | 经脉 / 神兵 / 拳脚 / 自创 / 领悟 | `probes/meridian/run.py` | 34 项（`dukangyin` / 神兵特效进 `final_attr('atk')`；领悟状态机仅在私服 `client_fz`，按配置表 + 6 端点契约） |
| MOD-04 | 任务（主线 / 师门 / 师门建设 / 日常） | `probes/task/run.py` | 34 项（`BootRuntime` 全全局；`Observable` 由 CORE-06H 覆盖） |
| MOD-05 | 地图 / 行动 / 移动 / 挂机 | `probes/map/run.py` | 23 项（`fb01` 45 房间、`getStep`、行动力扣减、挂机 60/120s、MapRole） |
| MOD-06 | 战斗系统（固定种子无头战斗） | `probes/fight/run.py` | PASS（公式 7/7；seed=42 跑完 1851 帧 / 4526 事件；同种子轨迹哈希一致） |
| MOD-07 | 家园（买地 / 摆家具 / 派仆人） | `probes/homeland/run.py` | 26 项（专属端口 7917；银票实扣/地契入包/账本回读；state 快照还原） |
| MOD-08 | 比武 / PVP / 论剑 | `probes/biwu/run.py` | 29 项（私服 7900：join_fight2 → fight2/4 → headless_fight → report_fight_result2 幂等 → 领奖） |
| MOD-09 | 活动 / 商城 / 钱包 / 邮件 | `probes/activity/run.py` | 27 项核心 + 11 项辅助（私服 7900：`buy_black_goods` 元宝实扣 + 入包 + 幂等、`get_login_reward` state 1→2、元旦 2→5；grep 断言降为 `[辅助]`） |
| MOD-10 | 挑战地图 / 梦境 / 传承 / 师门 / 杂项 | `probes/challenge/run.py` | 26 项（hdfb0505 86 房、梦境 7 房、传承 `nextRole`、师门建设字段、科举/图鉴/挂机产出） |

> UI 探针：`probes/ui/run.py`（无参 = UI-01 32 项；`--panels A` = UI-02 26 项）、`probes/ui/fight_demo.py`（UI-04 24 项）。

## 自检与回归

解释器固定用 `D:/software/python/python`（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography），在 `E:/PythonProject/fzjh_re` 下执行：

```bash
P=D:/software/python/python
$P pc_client/core/loader.py            # 基座自检：7/7 shim、14/14 全局、Lua 5.2（RESULT: PASS）
$P pc_client/lua_host.py               # 公式 / 技能曲线宿主冒烟
$P pc_client/role_host.py              # Role 属性链 9/9 对拍
$P pc_client/run_tests.py              # 全量回归（23 项，串行，约 3.5 分钟；rc=0 全绿）
$P pc_client/run_tests.py --list       # 列出 23 项
$P pc_client/run_tests.py --only biwu challenge activity   # 只跑子集（调试）
$P pc_client/run_tests.py --only net,boot                  # 支持逗号或空格分隔
```

全量 23 项（`run_tests.py`）：`storage → cc → bus → net → third → role → skill → boot → fight → replay → meridian → task → map → biwu → challenge → activity → ui → ui_panels_a → ui_fight_demo → core_loader → lua_host → role_host → core_loop`；每项退出码 0 且无 `RESULT: FAIL` 才 PASS，任一失败整体 rc=1；报告覆盖写入 `tests/test_report.md`。套件每项前后清理残留 `fz_boot_server`（7900，只杀 fz_boot_server 进程）、清理探针临时项（前缀 `fz_task_ / fz_replay_ / fzjh_storage_probe_ / fzjh_zip_import_ / fzjh_v2_`）、replay 前后快照还原 `fixtures/`；INT-02H 起 `biwu / challenge / activity` 带 `preserve_state`：跑前按字节快照 `jhserver/data` 下 wallet / items_state / action_festival_state / shop_store_state / biwu_state（含根级 legacy 候选），跑后按字节还原并清理运行期新建残留（`biwu_state.json` 保证还原）。

单独跑模块探针：`$P pc_client/probes/<mod>/run.py`（会起私服的项见下）；`$P pc_client/probes/ui/run.py --panels A`、`$P pc_client/probes/ui/fight_demo.py`。

需要私服 7900 的探针：`net / boot / replay / biwu / activity`（`LocalServer` 模式：7900 未开则临时拉起，跑完关闭；MOD-07 用 7917）。探针内置 socket 守卫，只允许 127.0.0.1 / ::1 / localhost，绝不连接官方 `119.23.215.99:9529`。**注意**：多个探针共用 7900 与同一账号状态文件，不要在并行任务的同一时刻跑两个起私服的探针。

## 文件地图

| 路径 | 作用 |
|---|---|
| `core/loader.py` | **运行时装配唯一入口**：`SHIM_ORDER`（7 个 shim 顺序）、`create_runtime()`（默认 `lua52`，`PC_LUA_RUNTIME=51` 回退）、`DEFAULT_ASSETS=apk_decrypted/assets`（需要官方解剖资产时传 `assets=.../apk_official_decrypted/assets`）、`build_pkg_path()` |
| `core/storage.py` | 真实存档层（CORE-01）：`Storage(saves_dir)`（`saves/userdefault.json` + `saves/luaTablePath/<md5>`，JHHU02 容器）、`export_zip/import_zip`（PC 备份包 / 官服账号 v2 包 / 裸包）、`open_runtime()`、`lua_to_py/py_to_lua/norm_json` |
| `core/cc_runtime.py` | cocos 控制面（CORE-02）：`CCRuntime(L)` → `tick/step/run_for/schedule/schedule_once/cancel/pending/silent/on_add_child/listeners/stats` |
| `core/loop.py` | 主循环控制面（CORE-04）：`MainLoop(L)` → `tick/step/run_for/run_until/drain/add_block/add_coroutine/add_async/set_logic_loop/set_render_loop/count/pool_count/pending/stats/errors` |
| `core/net.py` | 网络层（CORE-05）：`NetRuntime(L)`、`_PC_NET` 桥、JMForLua 容器（JHHU02 / FZJH03 会话钥）、`register_keys` / `handshake` / `verify_signature`、同步 `request_sync` |
| `core/boot.py` | 启动链（CORE-06/06H）：`BootRuntime`（32 全局注入 + `User:loadRole` + 自动拉起私服 7900 + 握手 + 启动闸门 + `download_user_file_2`）；默认 `apk_official_decrypted/assets` |
| `core/replay.py` | 录制/回放（CORE-07）：`FixtureStore` / `RecordingNet` / `ReplayNet` / `StartupChainRunner` / `UndefinedGlobalGuard` / `ReplayLogger` |
| `core/ui_bridge.py` | UI 线程桥（UI-01）：跨线程 `post/post_delayed` → Qt `QueuedConnection` 主线程派发、防重入、shutdown 排空 |
| `lua_host.py` / `role_host.py` | 公式/技能曲线宿主；最小存档 → `Role` → 属性链宿主（`RoleHost` / `RoleHandle`，9/9 手算对拍） |
| `bootstrap.lua` / `role_bootstrap.lua` | 旧的兼容入口（dofile 7 shim）与裁剪版 `Role:init()`；新代码一律走 `core/loader.py`，boot 走完整 `User:loadRole` |
| `constants.lua` | 从 `Definition.lua` 提取的 167 个全局常量 |
| `shims/00_env.lua` | 第 0 节 Lua 5.1 专有 API 垫片 + 目录全局 + 常量 + 时间/printTable + 原版 `extends`/cocos functions + `pairs` 认 `__pairs`（CORE-00H）+ `require` 兼容 `.lua` 后缀（CORE-00I）+ `EMPTY_FUNC` |
| `shims/10_cc.lua` | cocos 无头 shim（CORE-02）：`_PC_CC` 调度器、`cc.Director`、`cc.Node`+30 余子类、`ccui.*`、常量枚举、静默开关/监听收集、未知符号 stub、默认 `cc.UserDefault`/`cc.FileUtils`、`display`/`device` 全局 |
| `shims/20_third.lua` | third 直通（CORE-03）：rx / async / coroutine / encryptor / json / http / module / cache / Random / inherit / class / dotween / tableProxy / TableToString + 全局别名 |
| `shims/30_helper.lua` | 原版 `app.Helper`（2176 行 / 84 方法）+ 4 处无头补丁（`isNan` 数值语义、`mathCeil/mathRound`、全局别名、`getValueFromScript` 别名） |
| `shims/40_storage.lua` | 存储双模式（CORE-01）：无 `_PC.storage` 为内存桩；有则走原版 `app.DataBase` + 原版 `md5`/`tableToString`，`cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py` |
| `shims/50_net.lua` | 网络层（CORE-05）：真实 `cc.XMLHttpRequest`（线程池 + 主线程 pump）、`JMForLua` 走 `_PC_NET`、全局 `json` 换原版 `third.json.json`、`Net.request/register_keys` 辅助；`HttpManager.recordClickTask` 最低桩 |
| `shims/60_bus.lua` | 协程/事件底座（CORE-04）：原版 `CoroutinePool`/`CoroutineStack`/`AsyncFunction`/`MessageCenter`/`scheduler`、`socket.gettime/sleep`、`Game` 钩子桩（含 CORE-06 `getDomain/getPlatformId/getVersion/getChannelId/getPackageId/isTesting`、`socket` 进 `package.loaded`）、`_PC_BUS.step(dt)` |
| `shims/README.md` | shim 所有权表 + 加载顺序 + 缺口提交流程（改 shim 前先读） |
| `probes/<mod>/run.py` | 各卡自检探针（见上表）；`probes/ui/` 含 UI-01/02 探针与 `fight_demo.py` |
| `fixtures/` | 启动链录制 fixture 6 条（`01_exchange_publickey` … `06_download_user_file_2`）+ README |
| `run_tests.py` + `tests/test_report.md` | 全量回归套件与最近一次报告（23 项） |
| `ui/` | `main_window.py`、`theme.py`、`widgets/`、`panels/`（UI-01/02 + UI-03 在途面板）、`fight_view.py`、`fight_panel.py` |

## 关键设计 / 踩坑

1. **模块一律 `require`，不要 `dofile`**：绕过 `package.loaded` 会重复执行（`Skill.lua` 二次执行会崩）。
2. **运行时是 Lua 5.2**：原版协程在 `xpcall` 里 yield，5.1 会报 `attempt to yield across metamethod/C-call boundary`；`00_env.lua` 第 0 节补齐 5.1 专有 API。
3. **`cc.exports = _G`**：原版 Loader 用 `cc.exports.X = require(...)` 写全局。
4. **FZJH03 会话钥**：`exchange_publickey` 解出的是 JSON 密钥表，`k` 是 32 个 ASCII 字符直接作 AES-256 key；iv=`PcIQIZifRalhZ88n`；`50_net.lua` 登记后会话生效。响应签名 `md5(time & nonce & 原始响应hex & T_TOKEN)`，豁免 `get_time/get_token/report_cheat/getWebConfig`。
5. **`Storage.attach` 会重载 `40_storage.lua`**，之后必须再 `NetRuntime(L)`（或按 `core/loader.py` 的封装顺序）才能保留 `50_net` 的 `json`/JMForLua。
6. **headless 全局坑**：`Definition.lua:666` 会把 `00_env` 的 no-op `PopText` 覆盖成 UI 版（→ `app.Resource` 缺 `Layer/PartUI/PartUI.lua`）；`Definition.lua:260` 重置 `WEB_TIME=0`，需显式 `SetTime(ts)`；`BaseMap:ctor` 需全局 `Observable`（CORE-06H 已由 boot 注入）；`CalHangUpTaskRewards:getRewards` 首次返回 nil（连调两次）；`BaseMap:getStep` 目标不可达会死循环（只测可达节点/加循环上限）。
7. **战斗无头化**：`probes/fight/headless_fight.lua` 复刻 `FightRunner:newRun` 拓扑（`HeadlessUpdater` 10FPS 逻辑帧 + `EventSink` + `writeBack`）；`AnimResManager` 依赖 spine38，无头用 `package.preload` 桩；`LogSystem.enabled=false`。EventSink 事件对象不适合当稳定数据源（`doViewEvent` 需真实 uiNode），UI-04 改用逐帧 `snapshot`。
8. **先天天赋不能 `setAttr`**：`Role_Attr:setAttr` 对 `str/dex/con/int` 直接 return，测试改 `secStr` 等后天属性。
9. **属性链实测**（`role_host` 默认档 `测试侠客 lv=50`，无装备）：atk `580.4919479` / def `207.8444331` / dodge `104.021728` / parry `151.875` / effectStr `35` / effectDex `22.5`；`setAttr('secStr',30)` 后 effectStr `45`、atk `648.7851182`（9/9 手算一致）。

## 未决 shim 缺口（`pm.py shims` = 6 条 PENDING）

请求原文在 `pc_client/shims/requests/<module>.lua`（并同步到 `pm/shim_requests/`）；core 合并进公共 shim 后 `python pm/pm.py shim-done <module>`。探针内均有本地兜底（不阻塞验收），共性诉求：**`LogSystem` / `AchievementSystem` 全局**（`core/boot.py` load_loader_globals 列表各 +1）、**`PopText` 静默层**（`Definition.lua:666` 覆盖后按 headless 重设）、**`Layer/PartUI/PartUI.lua` 哑层**、**`HttpManager.isNeedNewEncript` 桩**。

| 请求文件 | 来源卡 | 缺口（建议落点） | 状态 |
|---|---|---|---|
| `mod_activity.lua` | MOD-09 | `LogSystem` 全局（boot）；`PopText` 静默层；`WEB_TIME` 需 `SetTime`（记录） | PENDING |
| `mod_biwu.lua` | MOD-08 | `Layer/PartUI/PartUI.lua` 哑层（`app.Resource`）；`HttpManager.isNeedNewEncript` nil + `BaseHttp` mixed-key json 编码（记录，探针改走 `Net.request`） | PENDING |
| `mod_challenge.lua` | MOD-10 | `AchievementSystem` 全局（boot）；`WEB_TIME`（记录）；`getRewards` 首次 nil（原版 bug，记录） | PENDING |
| `mod_fight.lua` | MOD-06 | `AnimResManager` 无头桩（spine38 动画资源表，建议 10_cc 或独立桩）；`FightLog` 噪声已用 `LogSystem.enabled=false` | PENDING |
| `mod_meridian.lua` | MOD-03 | `Audio` / `PopText` / `XingZhenEffects` 静默哑对象（10_cc）；`Record` 写档链 `DataBase:getLuaTable/setLuaTable` + `HttpManagerEx` 上报桩（CORE-01/06）；`ShenBingEffct` 全局已被 boot 覆盖 | PENDING |
| `mod_task.lua` | MOD-04 | `Observable` 已由 CORE-06H 落地；剩 `PopText` 被 `Definition.lua:666` 覆盖（→ `Layer/PartUI/PartUI.lua`）待静默层兜底；`Role_Map:getCurrMap` 依赖地图场景（记录） | PENDING |
| `mod_homeland.lua` | MOD-07 | 新请求（尚未复制到 `pm/shim_requests/` 登记）；待总头登记后合并 | 待登记 |

已合并并 `.done`：`mod_role.lua`、`mod_skill.lua`、`mod_map.lua`（`mod_role/mod_skill` 的 6 条由 CORE-06 解决；`mod_map` 的 `Observable` 由 CORE-06H 解决）。

## 待办（剩余工作）

- **UI-03**：核心界面组 B（任务、地图挂机、商店、活动签到、邮件、设置等 7 面板，claimed 进行中）；验收后解锁 **INT-01** 端到端联调。
- **INT-03**：打包发布（Windows 可双击运行；PyInstaller 未安装，需 pip 或 embeddable Python）。
- **INT-04**：资源解包（可选）；**UI-05**：长尾界面（M3/M4 后按屏切块）。
- **6 条 PENDING shim 缺口**（见上）待 core 合并；`mod_homeland.lua` 待登记。
- 真实客户端导出的存档 zip 样本到位后给 `Storage.import_zip` 加分支（当前仅合成样本）。
- 进度与验收记录见 `pm/progress/`、`pm/HANDOFF.md`、`pm/risks.md`。

## 依赖

- `lupa 2.9`、`PyQt5 5.15`、`requests`、`Pillow`、`cryptography`（均在 `D:/software/python/python`）
- 私服：`jhserver/fz_boot_server.py`（只读，探针自动拉起 `127.0.0.1:7900 --no-relay --no-snapshot`）
