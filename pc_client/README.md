# pc_client · Python 宿主 + 原版 Lua 逻辑（headless 客户端）

> 目标：验证并实现"用 Python 跑原版游戏逻辑"——**不重写 Lua**，用 lupa 内嵌 **Lua 5.2** 直接执行解密的原版模块（Lua 5.1 专有 API 由 `shims/00_env.lua` 第 0 节垫片补齐；`PC_LUA_RUNTIME=51` 可回退对照，见 `pm/decisions/0002-lua52-runtime.md`）。
>
> 文档快照：2026-12-20 16:45（阶段1 验收：GameHost/BootRuntime 登录链、51 面板 wiring、GUI E2E、冻结 exe 自带私服）。框架/看板/坑清单以 `pm/HANDOFF.md`、`pm/README.md`、`pm/board.json` 为准；本文件只描述 `pc_client/` 的当前形态。

## 状态总览

> 看板数字（2026-12-20 16:45）：**58 卡盘 / done 57 / 155.7 人日**；UI-05 长尾 A–H+Z 全 done；阶段 1（UI-06A–E + UI-05J）已验收，剩 **UI-06F**（0.2g，main.py 挂载 51 面板）待做；`run_tests.py` **29 项**；`pm.py shims` **0 PENDING（10/10 done）**；回归 `run_tests.py` **28 项 PASS**；dist 已于 UI-05Z 重打包（含 commit 标记）。

| 层 | 状态 | 内容 |
|---|---|---|
| 基座 CORE-00..04 | ✅ done | `core/loader.py`（Lua 5.2 装配 **7 个公共 shim + 14 关键全局**）、真实存档 `core/storage.py`、cc 无头运行时 `core/cc_runtime.py` + `10_cc.lua`、third `20_third.lua`、原版 Helper `30_helper.lua`、协程/事件底座 `60_bus.lua` + `core/loop.py` |
| 网络 CORE-05 | ✅ done | `core/net.py` + `50_net.lua`：`cc.XMLHttpRequest` 线程池 + 主线程 pump + JMForLua `JHHU02/FZJH03` + 响应签名校验 + `exchange_publickey` 会话钥；`DOMAIN=http://127.0.0.1:7900/api/v5/`、`PC_NET_ROOT=http://127.0.0.1:7900/`；`probes/net/run.py` 47 项 |
| 启动 CORE-06 / 06H / 06I | ✅ done | `core/boot.py` `BootRuntime`：按原版 `Loader.lua` 顺序注入 **32 个全局** → 完整 `User:loadRole`（`Role:init` 全量）→ 自动拉起私服 7900 → 握手 → `get_token/get_time/getWebConfig/get_partition_list2/download_user_file_2`；CORE-06H 补 `Observable`；CORE-06I `download_role` 对密文 `data` 先 `net.decrypt` 再 `json.loads`；`probes/boot/run.py` 13 项 |
| 回放 CORE-07 | ✅ done | `core/replay.py`：`FixtureStore` / `RecordingNet` / `ReplayNet` / `StartupChainRunner` / `UndefinedGlobalGuard` / `ReplayLogger`；`fixtures/` 6 条启动链录制；`probes/replay/run.py` 25 项（录制 → 停服断网回放同 Role） |
| 模块层 MOD-01..10 | ✅ done | 见下表，全部 headless 自检 PASS（官方解剖资产 `apk_official_decrypted/assets` 为主） |
| UI-01 / UI-02 | ✅ done | UI-01：`ui/main_window.py`（暗色 QSS）、`ui/theme.py`、`ui/widgets/`（虚拟列表/背包格/属性条/富文本/Toast/自绘弹窗队列/BindManager）、`core/ui_bridge.py`（UI 线程派发），`probes/ui/run.py` 默认 32 项；UI-02：`ui/panels/` 核心面板 A（Login/MainHUD/Attr/Bag/Skill/Meridian），`--panels A` 26 项 |
| UI-03 / UI-03H / UI-04 | ✅ done | UI-03：核心界面组 B 7 面板（Task/Map/Store/Activity/Settings/Mail/CommonDialog）+ `asset_icon.py`（读 `assets/index.json`，缺资源纯文本降级），`--panels B` **52 项**（原 46 条行为断言保留 + 6 条收尾断言）；UI-03H 改 `TemporaryDirectory`、删自设 PopText 兜底、B3 `QSignalSpy` 真等、B4 公开 `Store:initStore` 链；UI-04：`ui/fight_view.py` + `ui/fight_panel.py` + `probes/ui/fight_demo.py` 24 条断言 |
| UI-05 长尾 | A–H ✅ done；Z ✅ done | 已拆 **UI-05A..H + UI-05Z**（`pm/plans/UI-05-split.md`，30.0g 守恒）：**A** 武学养成 26 / **B** 家园 36 / **C** 比武 39 / **D** 挑战 27 / **E** 图鉴棋牌 23 / **F** 经济 51 / **G** 社交 24 / **H** 扫尾 34 项（各自 `lt_*.py`）；**Z** 聚合收口：`probes/ui/run.py --panels all` 逐个真实执行 11 组（UI-01/A/B + A–H）累计 **370 项** PASS；`panels/__init__.py` 导出全部 35 个新 panel + 分组常量。UI-05 母卡估时 0 收尾 |
| 回归 INT-02..02J / UI-05Z | ✅ done | `run_tests.py` 一条命令串行全量自检 **28 项 PASS**（报告覆盖写 `tests/test_report.md`）：INT-02 基线 → **INT-02H** 补 `biwu/challenge/activity` + `preserve_state` → **INT-02I** 补 `homeland`/`ui_panels_b` + `.fzjh_suite.lock`/端口门禁/`no_role_baseline` → **INT-02J** 补 `e2e`/`assets_extract` + 整树状态快照 + assets 快照保护 → **UI-05Z** 补 `ui_panels_all`（600s）；共 **28 项** |
| 资源/打包/联调/收敛 | ✅ done | **INT-04/04H**：`assets_extract/run.py` 只读 APK 解包 → `pc_client/assets/`（icons/avatars/maps/audio + `index.json`，1.9MB；`.tmp_build` + `os.replace` 原子提交，10 项）；**INT-01**：`core/e2e.py` 真实私服全链路 21 项；**INT-03**：`packaging/build_exe.py` + `main.py --smoke` + `smoke.py` 10 项（PyInstaller onedir，产物 277.9MB，gitignore；dist 已由 UI-05Z 重打包（覆盖式合入，无旧硬编码，BUILD_INFO 带 commit））；**INT-05**：`probes/_common.py` 收敛 6 探针 LocalServer/chk + 去 4 处硬编码默认路径；**CORE-08**：合并最后 3 条 shim，`pm.py shims` **0 PENDING（10/10 done）**；**DOC-01..04** 已同步（UI-05Z 收口终态） |

### 模块探针（MOD-01..10）

| 卡 | 内容 | 探针 | 断言 / 说明 |
|---|---|---|---|
| MOD-01 | 角色 / 装备 / 背包 / 物品 | `probes/role/run.py` | 装备/属性 6 项 + 物品增删 8 例（`RoleHost` + 原版公式对拍） |
| MOD-02 | 武学 / 技能 | `probes/skill/run.py` | 18 项（经验曲线、准备位、突破材料、自创武学入口） |
| MOD-03 | 经脉 / 神兵 / 拳脚 / 自创 / 领悟 | `probes/meridian/run.py` | 34 项（`dukangyin` / 神兵特效进 `final_attr('atk')`；领悟状态机仅在私服 `client_fz`，按配置表 + 6 端点契约） |
| MOD-04 | 任务（主线 / 师门 / 师门建设 / 日常） | `probes/task/run.py` | 34 项（`BootRuntime` 全全局；`Observable` 由 CORE-06H 覆盖） |
| MOD-05 | 地图 / 行动 / 移动 / 挂机 | `probes/map/run.py` | 23 条（`fb01` 45 房间、`getStep`、行动力扣减、挂机 60/120s、MapRole） |
| MOD-06 | 战斗系统（固定种子无头战斗） | `probes/fight/run.py` | PASS（公式 7/7；seed=42 跑完 1851 帧 / 4526 事件；同种子轨迹哈希一致） |
| MOD-07 | 家园（买地 / 摆家具 / 派仆人） | `probes/homeland/run.py` | 26 项（专属端口 7917；银票实扣/地契入包/账本回读；state 快照还原） |
| MOD-08 | 比武 / PVP / 论剑 | `probes/biwu/run.py` | 29 项（私服 7900：join_fight2 → fight2/4 → headless_fight → report_fight_result2 幂等 → 领奖） |
| MOD-09 | 活动 / 商城 / 钱包 / 邮件 | `probes/activity/run.py` | 27 项核心 + 11 项辅助（私服 7900：`buy_black_goods` 元宝实扣 + 入包 + 幂等、`get_login_reward` state 1→2、元旦 2→5；grep 断言降为 `[辅助]`） |
| MOD-10 | 挑战地图 / 梦境 / 传承 / 师门 / 杂项 | `probes/challenge/run.py` | 26 项（hdfb0505 86 房、梦境 7 房、传承 `nextRole`、师门建设字段、科举/图鉴/挂机产出） |

> UI 探针：`probes/ui/run.py`（无参 = UI-01 32 项；`--panels A` = UI-02 26 项；`--panels B` = UI-03 52 项）、`probes/ui/fight_demo.py`（UI-04 24 条）；UI-05 分组探针 `probes/ui/lt_a_cultivation.py`（A 26）/ `lt_b_homeland.py`（B 36）/ `lt_c_pvp.py`（C 39）/ `lt_d_challenge.py`（D 27）/ `lt_e_collection.py`（E 23）/ `lt_f_economy.py`（F 51）/ `lt_g_misc.py`（G 24）/ `lt_h_sweep.py`（H 34）；`run.py --panels all` 逐个真实执行 11 组；全部 offscreen + `BootRuntime`，主断言为真实模型/真实往返，grep 类仅 `[辅助]`。

## 自检与回归

解释器固定用 `D:/software/python/python`（lupa 2.9 / PyQt5 5.15 / requests / Pillow / cryptography），在 `E:/PythonProject/fzjh_re` 下执行：

```bash
P=D:/software/python/python
$P pc_client/core/loader.py            # 基座自检：7/7 shim、14/14 全局、Lua 5.2（RESULT: PASS）
$P pc_client/lua_host.py               # 公式 / 技能曲线宿主冒烟
$P pc_client/role_host.py              # Role 属性链 9/9 对拍
$P pc_client/run_tests.py              # 全量回归（28 项，串行，约 5 分钟；rc=0 全绿）
$P pc_client/run_tests.py --list       # 列出 28 项
$P pc_client/run_tests.py --only biwu challenge activity   # 只跑子集（调试）
$P pc_client/run_tests.py --only net,boot                  # 支持逗号或空格分隔
```

全量 **28 项**（`run_tests.py` 顺序）：`storage → cc → bus → net → third → role → skill → boot → fight → replay → meridian → task → map → biwu → challenge → activity → homeland → e2e → assets_extract → ui → ui_panels_a → ui_panels_b → ui_panels_all → ui_fight_demo → core_loader → lua_host → role_host → core_loop`。每项退出码 0 且无 `RESULT: FAIL` 才 PASS，任一失败整体 rc=1；报告覆盖写入 `tests/test_report.md`。

套件护栏（R17/R20）：
- **互斥锁**：启动创建 `.fzjh_suite.lock`（JSON pid/started/argv）；存活锁占用或 7900/7917 被外部会话占用 → 直接 rc=2 不抢占；过期锁自动清理；结束时（含异常）释放自己的锁。
- **私服与端口**：`net / boot / replay / biwu / activity` 自启 127.0.0.1:7900，`homeland` 自启专属 127.0.0.1:7917，`e2e` 自管三轮 7900 起停（套件不双重启动）；每项退出后校验端口释放。
- **状态保护**：`biwu / challenge / activity / homeland / e2e` 标记 `preserve_state`，执行前按字节快照 `STATE_NAMES` 角色状态 + `jhserver` 根级 `*.json` + 整棵 `jhserver/data`、`saves`、`backups`、`work` 树（含目录结构），跑后按字节还原并删除运行期新建文件/目录/根级残留；`boot / replay` 带 `no_role_baseline` 临时还原「account_archive active=0 + 无 active_role.json」基线并在跑后原样还原。
- **fixtures / assets**：`replay` 前后快照还原 `fixtures/`；`assets_extract` 前后快照 `pc_client/assets`（内容 + atime/mtime ns）并清理 `.tmp_build`。
- **临时目录**：每项前后清理 `fz_task_ / fz_replay_ / fzjh_storage_probe_ / fzjh_zip_import_ / fzjh_v2_ / fz_ui03_` 前缀项。

单独跑模块探针：`$P pc_client/probes/<mod>/run.py`（会起私服的项见下）；`$P pc_client/probes/ui/run.py --panels A|B`、`$P pc_client/probes/ui/fight_demo.py`、`$P pc_client/probes/ui/lt_a_cultivation.py` / `lt_b_homeland.py` / `lt_c_pvp.py` / `lt_d_challenge.py`。

需要私服的探针：`net / boot / replay / biwu / activity` 与 `ui/lt_c_pvp.py` 用 7900 `LocalServer`（未开则临时拉起，跑完关闭）；`homeland` 用专属 7917；`e2e` 自管 7900；`ui/lt_a_cultivation.py`、`lt_b_homeland.py`、`lt_d_challenge.py` 走本地/临时桩不占端口。探针内置 socket 守卫，只允许 127.0.0.1 / ::1 / localhost，绝不连接官方 `119.23.215.99:9529`。**注意**：多个探针共用 7900 与同一账号状态文件，回归请走 `run_tests.py`（有锁与整树状态还原），不要在并行任务同一时刻另起起私服的探针。

## 文件地图

| 路径 | 作用 |
|---|---|
| `core/loader.py` | **运行时装配唯一入口**：`SHIM_ORDER`（7 个 shim 顺序）、`create_runtime()`（默认 `lua52`，`PC_LUA_RUNTIME=51` 回退）、`DEFAULT_ASSETS=apk_decrypted/assets`（需要官方解剖资产时传 `assets=.../apk_official_decrypted/assets`）、`build_pkg_path()` |
| `core/storage.py` | 真实存档层（CORE-01）：`Storage(saves_dir)`（`saves/userdefault.json` + `saves/luaTablePath/<md5>`，JHHU02 容器）、`export_zip/import_zip`（PC 备份包 / 官服账号 v2 包 / 裸包）、`open_runtime()`、`lua_to_py/py_to_lua/norm_json` |
| `core/cc_runtime.py` | cocos 控制面（CORE-02）：`CCRuntime(L)` → `tick/step/run_for/schedule/schedule_once/cancel/pending/silent/on_add_child/listeners/stats` |
| `core/loop.py` | 主循环控制面（CORE-04）：`MainLoop(L)` → `tick/step/run_for/run_until/drain/add_block/add_coroutine/add_async/set_logic_loop/set_render_loop/count/pool_count/pending/stats/errors` |
| `core/net.py` | 网络层（CORE-05）：`NetRuntime(L)`、`_PC_NET` 桥、JMForLua 容器（JHHU02 / FZJH03 会话钥）、`register_keys` / `handshake` / `verify_signature`、同步 `request_sync` |
| `core/boot.py` | 启动链（CORE-06/06H/06I）：`BootRuntime`（32 全局注入 + `User:loadRole` + 自动拉起私服 7900 + 握手 + 启动闸门 + `download_user_file_2` / `download_role` 二次解密）；默认 `apk_official_decrypted/assets` |
| `core/replay.py` | 录制/回放（CORE-07）：`FixtureStore` / `RecordingNet` / `ReplayNet` / `StartupChainRunner` / `UndefinedGlobalGuard` / `ReplayLogger` |
| `core/ui_bridge.py` | UI 线程桥（UI-01）：跨线程 `post/post_delayed` → Qt `QueuedConnection` 主线程派发、防重入、shutdown 排空 |
| `core/e2e.py` | 真实私服端到端（INT-01，21 项）：握手/闸门/create_role/loadRole → task16 接取 → fb01 移动 → 挂机 60s → 购买/入包 → 上传 → 重启下载 → 再上传/再下载一致；自带 `LocalServer`（R16 残余，非 `_common`） |
| `lua_host.py` / `role_host.py` | 公式/技能曲线宿主；最小存档 → `Role` → 属性链宿主（`RoleHost` / `RoleHandle`，9/9 手算对拍） |
| `bootstrap.lua` / `role_bootstrap.lua` | 旧的兼容入口（dofile 7 shim）与裁剪版 `Role:init()`；新代码一律走 `core/loader.py`，boot 走完整 `User:loadRole` |
| `constants.lua` | 从 `Definition.lua` 提取的 167 个全局常量 |
| `shims/00_env.lua` | 第 0 节 Lua 5.1 专有 API 垫片 + 目录全局 + 常量 + 时间/printTable + 原版 `extends`/cocos functions + `pairs` 认 `__pairs`（CORE-00H）+ `require` 兼容 `.lua` 后缀（CORE-00I）+ `EMPTY_FUNC` |
| `shims/10_cc.lua` | cocos 无头 shim（CORE-02）：`_PC_CC` 调度器、`cc.Director`、`cc.Node`+30 余子类、`ccui.*`、常量枚举、静默开关/监听收集、未知符号 stub、默认 `cc.UserDefault`/`cc.FileUtils`、`display`/`device` 全局；CORE-08 末尾 `package.preload` 注入 `Layer/PartUI/PartUI.lua` 哑层 + `AnimResManager` 无头桩 |
| `shims/20_third.lua` | third 直通（CORE-03）：rx / async / coroutine / encryptor / json / http / module / cache / Random / inherit / class / dotween / tableProxy / TableToString + 全局别名 |
| `shims/30_helper.lua` | 原版 `app.Helper`（2176 行 / 84 方法）+ 4 处无头补丁（`isNan` 数值语义、`mathCeil/mathRound`、全局别名、`getValueFromScript` 别名） |
| `shims/40_storage.lua` | 存储双模式（CORE-01）：无 `_PC.storage` 为内存桩；有则走原版 `app.DataBase` + 原版 `md5`/`tableToString`，`cc.UserDefault`/`cc.FileUtils`/`JMForLua` 接 `core/storage.py` |
| `shims/50_net.lua` | 网络层（CORE-05 + CORE-08）：真实 `cc.XMLHttpRequest`、`JMForLua` 走 `_PC_NET`、全局 `json` 换原版 `third.json.json` 并加 `bind_json` mixed-key 幂等清洗、`Net.request/register_keys` 辅助 |
| `shims/60_bus.lua` | 协程/事件底座（CORE-04 + CORE-06）：原版 `CoroutinePool`/`CoroutineStack`/`AsyncFunction`/`MessageCenter`/`scheduler`、`socket.gettime/sleep`、`socket` 进 `package.loaded`、`Game` 钩子桩、`_PC_BUS.step(dt)` |
| `shims/requests/` | 10 份缺口请求文件（`mod_activity/biwu/challenge/fight/homeland/meridian/map/role/skill/task`），已全部 done（0 PENDING） |
| `shims/README.md` | shim 所有权表 + 加载顺序 + 缺口提交流程（改 shim 前先读） |
| `probes/_common.py` | 探针公共 harness（INT-05）：唯一 `LocalServer` / `chk` / `sec` / `read_contract` / `port_open` 实现，被 `activity/biwu/boot/homeland/net/replay` 复用 |
| `probes/<mod>/run.py` | 各卡自检探针（见上表）；`probes/ui/` 含 `run.py`（`--panels all` 聚合）、`fight_demo.py` 与 UI-05 的 `lt_a_cultivation.py` / `lt_b_homeland.py` / `lt_c_pvp.py` / `lt_d_challenge.py` / `lt_e_collection.py` / `lt_f_economy.py` / `lt_g_misc.py` / `lt_h_sweep.py` |
| `assets/` | INT-04 资源解包产物（icons 160 / avatars 40 / maps 11 / audio 8 + `index.json`，`assets_extract/run.py` 10 项；`asset_icon.py` 读取，缺资源纯文本降级） |
| `assets_extract/run.py` | INT-04/04H：只读 APK zip → `assets/`，`.tmp_build` 暂存 → `os.replace` 原子提交 + 陈旧差集精确删 |
| `packaging/` | INT-03/UI-05Z：`build_exe.py`（PyInstaller onedir 6.22.3，stage 覆盖式合入 + BUILD_INFO commit 标记）+ `main.py`（13 面板入口 `--smoke`）+ `smoke.py`（10 项）；`dist/` 产物 278MB 被 `.gitignore` 忽略；dist 已由 UI-05Z 重打包、无旧硬编码路径 |
| `fixtures/` | 启动链录制 fixture 6 条（`01_exchange_publickey` … `06_download_user_file_2`）+ README |
| `run_tests.py` + `tests/test_report.md` | 全量回归套件与最近一次报告（**28 项**） |
| `ui/` | `main_window.py`、`theme.py`、`widgets/`、`panels/`（UI-02/03/03H 13 面板 + `asset_icon.py` + UI-05A–D 15 面板 + UI-05E–H 12 面板 + `misc_dialogs.py` 8 弹窗 + `__init__.py` 导出 35 新 panel）、`fight_view.py`、`fight_panel.py` |

## 关键设计 / 踩坑

1. **模块一律 `require`，不要 `dofile`**：绕过 `package.loaded` 会重复执行（`Skill.lua` 二次执行会崩）。
2. **运行时是 Lua 5.2**：原版协程在 `xpcall` 里 yield，5.1 会报 `attempt to yield across metamethod/C-call boundary`；`00_env.lua` 第 0 节补齐 5.1 专有 API。
3. **`cc.exports = _G`**：原版 Loader 用 `cc.exports.X = require(...)` 写全局。
4. **FZJH03 会话钥**：`exchange_publickey` 解出的是 JSON 密钥表，`k` 是 32 个 ASCII 字符直接作 AES-256 key；iv=`PcIQIZifRalhZ88n`；`50_net.lua` 登记后会话生效。响应签名 `md5(time & nonce & 原始响应hex & T_TOKEN)`，豁免 `get_time/get_token/report_cheat/getWebConfig`。
5. **`Storage.attach` 会重载 `40_storage.lua`**，之后必须再 `NetRuntime(L)`（或按 `core/loader.py` 的封装顺序）才能保留 `50_net` 的 `json`/JMForLua。
6. **headless 全局坑**：`Definition.lua:666` 会把 `00_env` 的 no-op `PopText` 覆盖成 UI 版（→ `app.Resource` 缺 `Layer/PartUI/PartUI.lua`，CORE-08 已补哑层）；`Definition.lua:260` 重置 `WEB_TIME=0`，需显式 `SetTime(ts)`；`BaseMap:ctor` 需全局 `Observable`（CORE-06H 已由 boot 注入）；`CalHangUpTaskRewards:getRewards` 首次返回 nil（连调两次）；`BaseMap:getStep` 目标不可达会死循环（只测可达节点/加循环上限）。
7. **战斗无头化**：`probes/fight/headless_fight.lua` 复刻 `FightRunner:newRun` 拓扑（`HeadlessUpdater` 10FPS 逻辑帧 + `EventSink` + `writeBack`）；`AnimResManager` 依赖 spine38，无头用 `package.preload` 桩（CORE-08 已并入 `10_cc.lua`）；`LogSystem.enabled=false`。EventSink 事件对象不适合当稳定数据源（`doViewEvent` 需真实 uiNode），UI-04 改用逐帧 `snapshot`。
8. **先天天赋不能 `setAttr`**：`Role_Attr:setAttr` 对 `str/dex/con/int` 直接 return，测试改 `secStr` 等后天属性。
9. **属性链实测**（`role_host` 默认档 `测试侠客 lv=50`，无装备）：atk `580.4919479` / def `207.8444331` / dodge `104.021728` / parry `151.875` / effectStr `35` / effectDex `22.5`；`setAttr('secStr',30)` 后 effectStr `45`、atk `648.7851182`（9/9 手算一致）。
10. **探针 harness 统一**：`probes/_common.py` 是 `LocalServer/chk/sec/read_contract/port_open` 唯一实现（INT-05）；新探针直接 `from _common import ...`，不要复制。残余 `core/e2e.py` 自带一份 LocalServer（R16 WATCH，非 `_common`）。
11. **共享运行期状态**：`scopes.py` 的 mixed 文件（如 `misc_extra_state.json` 的 `recharge/yashi/email_auth` 账号键）会写到 `jhserver/` 根级，角色键写 `data/users/<acc>/roles/<rid>/state/`；探针/套件快照必须同时覆盖两处并在 finally 还原（UI-05C 已实测并修复根级残留；`run_tests.py` 整树快照覆盖 `jhserver/data|saves|backups|work` ＋ 根级 `*.json`）。
12. **文档数字 = 看板数字**：`pc_client/README.md` / `shims/README.md` 的状态数字以 `pm.py status`、`pm.py shims`、`run_tests.py --list` 为准；R13/R25 要求杜绝「旧串」复发（建议 `gate --full` 增加旧串 grep 只读校验）。

## 未决 shim 缺口（`pm.py shims` = 0 条 PENDING，10/10 done）

> 所有缺口请求均在 `pc_client/shims/requests/<module>.lua`（并同步 `pm/shim_requests/`），已由 core 合并并以 `pm.py shim-done <module>` 关闭；当前 **0 条 PENDING**。共性缺口已全部落地：`LogSystem`/`AchievementSystem` 由 `core/boot.py` 注入；`PopText/RichPrint/PopYuanBaoBuyItemLayer` 静默层由 boot 在 `Definition` 加载后重设；`Layer/PartUI/PartUI.lua` 哑层 + `AnimResManager` 无头桩在 `10_cc.lua`；`Audio`/`XingZhenEffects` 静默表、`DataBase:getLuaTable/setLuaTable`、`HttpManagerEx:addRecordCount`、`Game`/`HttpManager.isNeedNewEncript=false` 由 `core/boot.py` 注入；`50_net.lua` `json.encode` mixed-key 清洗。

| 请求文件 | 来源卡 | 缺口（已落地落点） | 状态 |
|---|---|---|---|
| `mod_role.lua` | MOD-01 | `EMPTY_FUNC`（00_env）；`ShenBingEffct` 全局（boot） | ✅ done（CORE-06） |
| `mod_skill.lua` | MOD-02 | `HttpManagerEx`/`Item` 全局、`EMPTY_FUNC`、走完整 `User:loadRole` | ✅ done（CORE-06） |
| `mod_map.lua` | MOD-05 | `Observable`（CORE-06H boot）；`getStep` 不可达死循环为原版 bug（记录） | ✅ done（CORE-06H） |
| `mod_activity.lua` | MOD-09 | `LogSystem` 全局（boot）；`PopText` 静默层；`WEB_TIME` 需 `SetTime`（记录） | ✅ done（CORE-06 boot） |
| `mod_challenge.lua` | MOD-10 | `AchievementSystem` 全局（boot）；`SetTime`；`getRewards` 首次 nil 原版 bug（记录） | ✅ done（CORE-06 boot） |
| `mod_task.lua` | MOD-04 | `Observable`（CORE-06H）；`PopText` 覆盖 → PartUI 哑层（CORE-08）；`getCurrMap` 依赖地图场景（记录） | ✅ done（CORE-06H/08） |
| `mod_homeland.lua` | MOD-07 | 家园探针缺口项目（boot 静默层/全局） | ✅ done（CORE-06 boot） |
| `mod_biwu.lua` | MOD-08 | `Layer/PartUI/PartUI.lua` 哑层 + `HttpManager.isNeedNewEncript` + `BaseHttp` mixed-key json 编码 | ✅ done（CORE-08） |
| `mod_meridian.lua` | MOD-03 | `Audio`/`PopText`/`XingZhenEffects` 静默；`Record` 写档链（`DataBase` luaTable + `HttpManagerEx:addRecordCount`）；`ShenBingEffct` 全局 | ✅ done（CORE-08） |
| `mod_fight.lua` | MOD-06 | `AnimResManager` spine38 无头桩（`10_cc.lua`）；`LogSystem.enabled=false` 关噪声 | ✅ done（CORE-08） |

> `reports/shim_gaps.md` 另记 2 条 UI/视图层不阻塞缺口（`FubenClient.lua:74 getIdfv` 设备标识、原 `app.Resource` 的 `Layer/PartUI/PartUI.lua` 已由 CORE-08 提供哑层）；非 shim 记录：`getStep` 不可达节点死循环、`CalHangUpTaskRewards:getRewards` 首次 nil、`Definition` 重置 `WEB_TIME=0`（需 `SetTime`）、`Definition.lua:666` 覆盖 `PopText`、领悟状态机只在私服 `client_fz`、EventSink `doViewEvent` 需真实 uiNode。

## 待办（剩余工作）

- **UI-05E** 图鉴/棋牌小游戏（done）：`tujian_panel.py`、`chessboard_panel.py`、`gambling_panel.py`、`minigame_panel.py` + `lt_e_collection.py`；复用 `_common.chk`，禁止恒真断言，`TemporaryDirectory` 隔离 saves、不写 `jhserver/data/**`。
- **UI-05F** 经济长尾（done）：黑市/充值/兑换/物品详情 4 面板 + `lt_f_economy.py`；黑市购买必须走真实 7900 网关（钱包实扣 + 入包 + 幂等重放），socket 守卫白名单仅本机并正面测拦截，状态快照 + finally 还原。
- **UI-05G** 社交/系统（done）：排行/社区/引导/称号外观 4 面板 + `lt_g_misc.py`；排行/社区若走私服端点须 HTTP 200 + errcode 0 + 可观测状态变化，称号外观写回读回验证。
- **UI-05H** 扫尾（done）：`misc_dialogs.py` + `lt_h_sweep.py`；≥8 屏/弹窗各有打开 + 数据 + 真实动作断言，禁止恒真断言。
- **UI-05Z** 聚合收口（done）：`--panels all` 逐个真实执行 `lt_a..h` 并汇总项数；`run_tests.py` 27→28 项（+`ui_panels_all`）全量 PASS；`panels/__init__.py` 导出全部新 panel；已修 P2①（重跑 `build_exe.py` 使 dist 不含旧硬编码路径）与 P2②（lt_a/lt_d 弱辅助断言）并随提交 `test_report.md`。
- **DOC-04**（done）：README/shims README/risks 快照同步至 12:20 现状；建议后续 `gate --full` 加文档数字校验（R25）。
- 真实客户端导出的存档 zip 样本到位后给 `Storage.import_zip` 加分支（当前仅合成样本）。
- 进度与验收记录见 `pm/progress/`、`pm/HANDOFF.md`、`pm/risks.md`。

## 依赖

- `lupa 2.9`、`PyQt5 5.15`、`requests`、`Pillow`、`cryptography`（均在 `D:/software/python/python`）
- 私服：`jhserver/fz_boot_server.py`（只读，探针自动拉起 `127.0.0.1:7900 --no-relay --no-snapshot`）
