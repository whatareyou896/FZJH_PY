# HANDOFF · 接手下一位 agent 先读这个（更新：2026-12-20 16:45，阶段1 收口：UI-06C/D/05J/06E 验收 done，57/58 done，gate --full 29/29 PASS；仅剩 UI-06F 0.2g 集成补卡）

> 框架用法见 `pm/README.md`；任务卡在 `pm/tasks/<ID>.md`；进度卡在 `pm/progress/`；本文件只写“现在在哪、怎么跑、踩过什么坑”。

## 1. 一句话状态

原版 Lua（解剖版 `apk_decrypted/assets`）已能在 **lupa + Lua 5.2** 里无头跑（网络层/启动链/回放/模块层 MOD-01..10 全部打通），全量回归 `run_tests.py` **27/27 PASS**（e2e + assets_extract 已纳入，套件互斥锁 + 整树状态还原）。当前：**🎉 全部收官：done 51/51 卡 / 151.0/151.0 人日（100%）**，todo/claimed/review 均 0，`pm.py shims` 0 PENDING（10/10 done）。UI-05Z 已验收（`--panels all` 11 组 / 370 项 PASS；`run_tests.py` 28 项；`gate --full` PASS；dist 已由 build_exe 重建 source_commit=bd5cce6，dist 内 *.lua 无 E:/PythonProject；lt_a/lt_d 弱断言已修）；UI-05 母卡（0g）已归档 done；risks R8/R25/R26 CLOSED。最终交付：`pc_client/`（51 面板 + 7 公共 shim + core + 28 项回归）+ `pc_client/packaging/dist/FZJHClient/FZJHClient.exe`。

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
| CORE-06H | 0.2 | boot 热修：`load_loader_globals` loadBase 段补 `Observable = require("app.extends.observable.Observable")`（解决了 mod_task/mod_map 共同缺口）；`probes/task/run.py` 去掉本地兜底并加「boot 注入」断言 | `pc_client/probes/boot/run.py`（13 PASS）、`probes/task/run.py`（34 PASS）|
| MOD-04 | 4 | `probes/task/run.py`：主线 task16 经接取→refreshTasks 计数→完成 submitTask（奖励入货币/入包）；师门 TeacherTask 接/交（贡献点/次数/奖励）；TeacherBuildSystem info/start/finish 写回；日常 Task2 挂机任务落字段；存档字段回写一致；缺口 `mod_task.lua` | `pc_client/probes/task/run.py`（34 项 PASS）|
| MOD-05 | 7 | `probes/map/run.py`：以 BootRuntime 建 `fb01`（45 房间）；getStep 相邻 1/隔一 2、条件索引 0→1；行动力扣减（jing/tili）；挂机 60s/120s 产出结算；MapRole 房间状态；缺口 `mod_map.lua`（已 closed） | `pc_client/probes/map/run.py`（23 项 PASS，两轮稳定）|
| UI-02 | 8 | `ui/panels/` 6 面板（Login/MainHUD/Attr/Bag/Skill/Meridian）自包含 QWidget、复用 UI-01 widgets；数据走 RoleHandle + 原版 API；`probes/ui/run.py --panels A` 分支（默认无参 UI-01 不动）；加点后 saveRole 重载持久化 | `pc_client/probes/ui/run.py --panels A`（26 项 PASS；默认 UI-01 PASS）|
| UI-04 | 5 | `ui/fight_view.py`（FightView/FighterCard 血内条+飘字+QTimer 1x/2x/跳过/自动）+ `ui/fight_panel.py`（FightPanel/自绘 ResultDialog）+ `probes/ui/fight_demo.py`；消费 MOD-06 逐帧 snapshot（放弃 doViewEvent 事件对象：需真实 uiNode），3 场 seed=42/43/44 后台线程+UiBridge 派发 | `pc_client/probes/ui/fight_demo.py`（24 项 PASS，两轮稳定）|

| MOD-08 | 5 | `probes/biwu/run.py`：join_fight2→fight2/4 匹配对手整档→MOD-06 战斗→report_fight_result2（含 10s 幂等重报）→get_fight_reward_list/get_fight_reward；ReplayPVPBattleRunner 桩 + 同 seed 轨迹一致；socket 守卫只连 127.0.0.1:7900（9 次 connect）；缺口 `mod_biwu.lua` | `pc_client/probes/biwu/run.py`（29 项 PASS）|
| MOD-10 | 5 | `probes/challenge/run.py`：挑战图 hdfb0505(86 房)/梦境 createMap(1) 7 房/传承 nextRole 持久化/TeacherBuildSystem 字段与资源/挂机 60s 2 条 + 科举图鉴 require；缺口 `mod_challenge.lua` | `pc_client/probes/challenge/run.py`（26 项 PASS）|
| INT-02 | 2 | `pc_client/run_tests.py`：一条命令串行 20 项全量回归（含 ui --panels A / fight_demo / lua_host 等），逐项 PASS/FAIL+耗时，任一失败 rc=1；自启私服前后清残留、replay 前快照还原 fixtures；写 `pc_client/tests/test_report.md` | `pc_client/run_tests.py`（20/20 PASS，~162s）|

| INT-05 | 1.0 | 新增 `probes/_common.py`（LocalServer/chk/sec/port_open/read_contract 唯一实现）；6 探针 activity/biwu/boot/homeland/net/replay 迁移复用；去硬编码默认路径（bootstrap.lua:19、00_env.lua:114、fight/run.py:43、fight_demo.py:52）；`class LocalServer` 仅剩 _common(1)+core/e2e(1 未越界)；换 cwd 跑 loader PASS；27/27 PASS（232s）| `pc_client/run_tests.py` |
| UI-05A | 5.0 | 4 面板（shenbing/self_created/fistfoot/practice）+ `lt_a_cultivation.py` 26 项：神兵装备→final_attr(atk) 533.74→597.41、ZhaoCreator setters、FistFootSystem setAccpoint、LianGong/XiuLian 状态 | `pc_client/probes/ui/lt_a_cultivation.py` |
| UI-05B | 3.5 | 3 面板（homeland 多 tab/house_skin/homeland_life）+ `lt_b_homeland.py` 36 项：DiQiModel:getDiQi→HomelandAttr.dq、ChangeHouseSkin useUI/buyUI 实扣 888→688、FurnitureModel:dinner jing 上升+次数 2→1；未启私服 | `pc_client/probes/ui/lt_b_homeland.py` |
| UI-05C | 3.0 | 3 面板（biwu/lunjian/pvp_match）+ `lt_c_pvp.py` 39 项：真实 7900 往返 join_fight2→fight2/4→report_fight_result2(幂等)→领奖；论剑 board/notice/record/msg；pvp_roleData_verify + PVPRoom/ReplayPVPBattleRunner；socket 守卫仅 127.0.0.1；biwu_state 快照还原 | `pc_client/probes/ui/lt_c_pvp.py` |
| UI-05D | 4.5 | 5 面板（challenge_map/dream/inherit/teacher_build/exam）+ `lt_d_challenge.py` 27 项：hdfb0505 86 房、Dream createMap(1)/MAX_FLOOR、createSeniorRole+nextRole 写回、TeacherBuild setGbpoint、Exam 读表 | `pc_client/probes/ui/lt_d_challenge.py` |
| CORE-08 | 0.8 | 合并最后 3 条 PENDING shim：10_cc `package.preload` PartUI 哑层 + AnimResManager 无头桩；50_net `bind_json` 清洗 mixed-key encode；boot 注入 Audio/XingZhenEffects 静默表、DataBase getLuaTable/setLuaTable、HttpManagerEx:addRecordCount、Game/HttpManager.isNeedNewEncript=false；`pm.py shims` 0 PENDING；27/27 PASS | `pc_client/run_tests.py` |
| CORE-06I | 0.2 | `core/boot.py:download_role()`：`doc['data']` 为 str 且以 `465a4a483033`（hex "FZJH03"）开头时先 `net.decrypt` 再 `json.loads`，明文/list 兼容；probes/boot 13 项 + e2e 21 项 PASS | `pc_client/probes/boot/run.py` |
| UI-03H | 0.3 | `probes/ui/run.py`：TemporaryDirectory 收尾（2 轮 0 `fz_ui03_*` 残留）、删自设 PopText/__POP 改断言 boot 静默注入、B3 QSignalSpy+真等 3s、B4 改公开 `Store:create()+setStore()+initStore`；`--panels B` 46→52 项 PASS | `pc_client/probes/ui/run.py --panels B` |
| INT-04H | 0.3 | `assets_extract/run.py`：`.tmp_build` 暂存 → 校验后 `os.replace` 原子提交 + 陈旧差集精确删（0 陈旧），不再全目录删；10 项 PASS、sha1 一致 | `pc_client/assets_extract/run.py` |
| INT-03 | 1.5 | `build_exe.py`（PyInstaller onedir 6.22.3）+ `packaging/main.py`（13 面板入口 `--smoke`）+ `smoke.py` 10 项：产物 277.9MB（dist/build gitignore）、冻结 exe offscreen 启动 2.19s<5s、lua52.pyd/PyQt5/shims/assets 随包 | `pc_client/packaging/smoke.py` |
| INT-02J | 0.3 | `run_tests.py` 25→27 项（+e2e、+assets_extract）；整树状态快照（89 文件+37 目录）、assets 快照保护；全量 27/27 PASS（~236s）| `pc_client/run_tests.py` |
| INT-01 | 2 | `core/e2e.py`（21 项 PASS）+ `reports/pc_client_progress.md`：真实私服全链路（handshake→闸门→create_role→loadRole→task16 接取→fb01 移动→挂机 60s→buyGoods→addItemCount→upload_user_file_3→重启下载→再上传→再重启下载），连续两次重启 money/items/skills 一致（money=77777）；运行期 19 份状态快照还原；发现 boot.py download_role 未二次解密（已开 CORE-06I） | `pc_client/core/e2e.py` |
| INT-02I | 0.3 | `run_tests.py` 23→25 项（+homeland[7917]+ui_panels_b[46 项]）；套件互斥锁 `.fzjh_suite.lock`（存活锁/端口被占 → rc=2 不抢占）、端口释放校验、boot/replay `no_role_baseline` 账号基线隔离、homeland 状态文件入 preserve_state；全量 25/25 PASS（~194s）| `pc_client/run_tests.py` |
| UI-03 | 8 | `ui/panels/` 组 B 7 面板（TaskPanel/MapPanel/StorePanel/ActivityPanel/SettingsPanel/MailPanel/CommonDialogPanel）+ `asset_icon.py`（读 INT-04 index.json，缺资源纯文本降级）；`probes/ui/run.py --panels B` 46 项：真实 acceptTask/submitTask、getStep/addRoomRole、QTimer 挂机 60s→原版产出、Store:buyGoods 实扣+入包、zip 导出再导入 182 键相等；默认/--panels A 分支不回归 | `pc_client/probes/ui/run.py --panels B` |
| INT-02H | 0.5 | `run_tests.py` 20→23 项（biwu/challenge/activity），`preserve_state` 快照还原 jhserver/data 状态（biwu_state 等 26 个状态文件哈希零变化）+ 清理残留私服；全量 23/23 PASS（205s）| `pc_client/run_tests.py` |
| INT-04 | 2 | `assets_extract/run.py`（10 项 PASS）：只读 APK zip 解包 → `pc_client/assets/`（icons 160 / avatars 40 / maps 11 / audio 8 + index.json，1.9MB，幂等 3 轮 sha1 一致）| `pc_client/assets_extract/run.py` |
| DOC-03 | 0.3 | `pc_client/README.md` + `shims/README.md` 同步到 CORE-05..07/MOD-01..10/INT-02/INT-02H；删过时待办与「3 条 PENDING」| `pc_client/core/loader.py` |
| MOD-07 | 3.5 | `probes/homeland/run.py`（26 项 PASS，专属端口 7917）：买地 get_land_store_list→bidding_land（银票实扣 remove_point + DiQiModel 地契入包 + HomelandAttr.dq）、摆家具 get_user_map→putin_furniture（账本回读 jjId）、派仆人 add_employee(管家+仆人)→update_employee_extra→get_employee_data 回读；state 快照+finally 还原、socket 守卫；缺口 `mod_homeland.lua` | `pc_client/probes/homeland/run.py` |
| MOD-09 | 6 | `probes/activity/run.py` 返工（27 项核心 PASS + 11 辅助）：私服 7900 真实购买 buy_black_goods（钱包元宝实扣 120 + fromNetworkGrantGoods 入包 + 幂等重放不重复扣）、真实签到 get_login_reward（奖励入包 + state 1→2）、元旦 set_login_yuandan_reward（2→5）；邮件/钱包保留原版模型断言；grep 降为 `[辅助]` 不计失败；状态快照还原 | `pc_client/probes/activity/run.py` |

| UI-05E | 3.5 | 4 面板（tujian/chessboard/gambling/minigame）+ `lt_e_collection.py` 23 项：图鉴 18 类+成就、棋盘 1000-1004+getChessInfo、赌坊货币真实读写 12345→12245→12495、小游戏 fishingInfo 7/puzzle 6；复用 _common.chk | `pc_client/probes/ui/lt_e_collection.py` |
| UI-05F | 3.0 | 4 面板（black_store/pay/exchange/goods_info）+ `lt_f_economy.py` 51 项：真实 7900 往返 black_market_store→buy_black_goods（元宝实扣 120+fromNetworkGrantGoods 入包+幂等重放）、get_yuanbao/get_applestore_list/check_pay_sign、周年兑换 7 档状态 1→2、ItemDescInfo 武器/护具详情；守卫仅本机+状态还原 | `pc_client/probes/ui/lt_f_economy.py` |
| UI-05G | 3.5 | 4 面板（ranking/community/guide/title_skin）+ `lt_g_misc.py` 24 项：声望 setAttr/getAttr 0→77、亲密度 0→33、GuideSystem 9 组+实例读回、称号 addTitle/containsTitle 写回读回、HouseSkin setSkinId/getSkinId | `pc_client/probes/ui/lt_g_misc.py` |
| UI-05H | 3.0 | `misc_dialogs.py` 8 个 QDialog + `lt_h_sweep.py` 34 项逐屏打开/字段校验/文案/确定动作 | `pc_client/probes/ui/lt_h_sweep.py` |
| DOC-04 | 0.3 | README + shims README + risks 快照同步到 12:20（27 项/0 PENDING/44 done/UI-05 A–D done E–H ready）；旧串 grep 0 命中 | `pc_client/core/loader.py` |
| UI-05Z | 1.0 | `--panels all` 11 组 / 370 项 PASS（UI-01 29 + A29 + B52 + lt_a26/b36/c39/d27/e23/f51/g24/h34）；`panels/__init__.py` 导出全量；`run_tests.py` 28 项（+ui_panels_all）；修 lt_a/lt_d 弱断言；`build_exe.py` stage 覆盖式 + BUILD_INFO(source_commit) 重建 dist（无 E:/PythonProject lua）；README/shims README 终态 | `pc_client/probes/ui/run.py --panels all` |
累计 **151.0 人日 / 51 张卡（51 卡盘 / 151 人日，100%）**（含过程登记的 hotfix/文档卡）。看板：`D:/software/python/python pm/pm.py status`。
备注（**未决 shim 关注**）：`pm.py shims` 6 条 PENDING（新增 mod_activity / mod_biwu / mod_challenge，`mod_map` 已 done）—— `mod_fight.lua`（AnimResManager spine38 无头桩）、`mod_meridian.lua`（`Audio/PopText/XingZhenEffects` 静默层；`Record`→`DataBase:getLuaTable/setLuaTable`+`HttpManagerEx` 桩；`ShenBingEffct` 已由 boot 覆盖）、`mod_task.lua`（`Observable` 已由 CORE-06H 落地；剩 `PopText` 被 `Definition.lua:666` 覆盖成 UI 版导致 headless 崩——需静默层兜底；`getCurrMap` 依赖地图场景）。`mod_map.lua` 已 `shim-done`（Observable 已解决，其余为原版 bug 记录）。非 shim 记录：`getStep` 不可达节点死循环、`CalHangUpTaskRewards:getRewards` 首次 nil、`Definition` 重置 `WEB_TIME=0`（需 SetTime）、领悟状态机只在 `client_fz`、EventSink `doViewEvent` 需真实 uiNode（改用 snapshot 逐帧数据）。`shims/README.md` 缺口区与当前状态已同步；`reports/shim_gaps.md` 剩 2 条 UI 层不阻塞缺口；`pc_client/README.md` 还停在 CORE-04 之后（已开 DOC-03）；项目计划书 §0.1 已更新到 22 卡 / 81.7 人日。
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
$P pc_client/probes/task/run.py      # MOD-04：34 项 PASS（主线/师门/师门建设/日常/存档回写）
$P pc_client/probes/map/run.py       # MOD-05：23 项 PASS（地图移动/行动力/挂机 60s/MapRole）
$P pc_client/probes/ui/run.py --panels A        # UI-02：26 项 PASS（默认无参 → UI-01 32 项 PASS）
$P pc_client/probes/ui/fight_demo.py            # UI-04：24 项 PASS（3 场后台线程+快照演出/跳过）
$P pc_client/core/boot.py            # 单条启动到 Role 摘要（atk / lv / name）
$P pc_client/core/loop.py            # 主循环冒烟 RESULT: PASS
$P pm/pm.py gate --full              # 只读区 + 回归
```
**解释器必须用 `D:/software/python/python`**（有 cryptography/lupa 2.9；默认 `python` 缺依赖）。

## 4. 下一步建议（W1→W2 关键路径）

> **最终目标收口 · 阶段 1（PC 端真正可玩）新卡 UI-06A–D（4.0 人日，W7）**：现打包 exe 仅 13 面板 + role_host 固定测试侠客（0 接线、无网络登录、dist 不含私服）。拆卡：**UI-06A**(1.0g, ready) GameHost 宿主 + `packaging/main.py` 切 BootRuntime/登录链 + `packaging/launcher.py` 私服启停 + build_exe 随包私服；**UI-06B**(1.2g, 依赖A) `MainWindow` 分组 + 51 面板全量注册 + `ui/panel_wiring.py` 核心 13 面板信号→真实模型；**UI-06C**(0.8g, 依赖A+B) `core/e2e_gui.py` GUI 点击流 E2E + run_tests 29 项；**UI-06D**(1.0g, 依赖B) `ui/panel_wiring_lt.py` 长尾 35 面板动作接线。口令文件 `pm/templates/dispatch/UI-06A..D.md`；全部验收后 55/55 卡、155/155 人日。
> **2026-12-20 15:30 更新**：UI-06A ✅ done（`lt_gui_boot.py` 12/12、`main.py --smoke` 10/10 status=online，GameHost 登录建角真实角色回填 HUD）；**UI-06B 已解锁 ready**；新增补卡 **UI-05J**（0.2g：`lt_c_pvp` 适配 active role 状态路径——UI-06A 验收暴露 create_role 后 38/39，还原基线后 39/39）与 **UI-06E**（0.5g：冻结 exe 自带私服 FZJHServer.exe + launcher frozen 模式 + lt_gui_frozen）；看板 57 卡/155.7 人日，done 52。
> **2026-12-20 15:55 更新**：**UI-06B ✅ done**（`lt_gui_panels.py` 77 项 PASS：51 面板分组注册 + 逐个 show 不崩 + 13 核心面板真实动作接线并经 host.wiring_actions 断言；`main.py --smoke` 10/10 且 `panel_wiring 接线` OK）→ 解锁 **UI-06C**(0.8g GUI E2E+29 项)、**UI-06D**(1.0g 长尾35面板接线)、**UI-05J**(0.2g lt_c_pvp active-role)、**UI-06E**(0.5g frozen exe 私服) 全 ready。看板 57 卡/155.7 人日，done 53 / 153.2 人日；口令 `pm/templates/dispatch/UI-06{C,D}.md`、`UI-05J.md`、`UI-06E.md`。
> **2026-12-20 16:45 阶段1 收口**：**UI-06C** ✅（`core/e2e_gui.py` 16 项 PASS：GUI 点击流 + 重启核对；`run_tests` 29 项）、**UI-06D** ✅（`panel_wiring_lt.py` + `lt_gui_longtail` 128 项，35 长尾面板 wired/11 display 标注）、**UI-05J** ✅（`lt_c_pvp` 适配 active role，39/39）、**UI-06E** ✅（`FZJHServer.exe` 随 dist + launcher frozen + `lt_gui_frozen` 22 项两轮 PASS）。**`pm.py gate --full`：29/29 PASS（352.6s，只读区未动）**；看板 **57/58 done，155.7/155.9 人日**；`pm.py shims` **0 PENDING**。复盘发现真实入口 `main.py` 仍只挂 13 面板（探针/e2e 自建 51 窗口）→ 开 **UI-06F**（0.2g ready）修 `main.py` 挂载 51 面板+重打包验证。

1. **项目收官**：51/51 卡、151/151 人日全部 done；`run_tests.py` 28/28 PASS；`gate --full` PASS；无剩余任务。
2. **后续可选（非任务板）**：R15 仓库瘦身（`git rm -r --cached apk_* jhserver/client_*`，需总头确认）、R16 except 过宽、R19 backups/stage 清理（`jhserver/backups` 361K、`packaging/dist/_stage_*` 已被 gitignore）。
3. **状态收口**：`pm.py shims` 0 PENDING；风险表 R14/R18/R21/R24 已 CLOSED；残余仅 R15（git 跟踪 1.57 万文件/29MB，总头收尾）与 R16 残余（`core/e2e.py` 仍自带一份 LocalServer）+ R19（运行期残留已 gitignore 且套件整树还原）。
4. **QA 二次审计（`pm/audit/2026-12-20_1200.md`，PASS 黄/无 P0）**：P1① 文档漂移复发 → 新开 **DOC-04**（0.3g，ready）；P1② 「14 提交未推」为本地 `origin/main` ref 未 fetch 的误报（ls-remote 实测远端已到 8493b75，已 fetch 同步；今后 push 后 `git fetch origin main` 再校验）；P2① dist 陈旧 → UI-05Z 收口时重跑 build_exe.py；P2② lt_a/lt_d 弱断言 → UI-05Z 一并修；P2③ R16 残余、P2④ R19 backups 留收尾。风险表：R13 重开 OPEN，新增 R25/R26。E/F/G/H 已写入审计硬要求（E：_common+禁恒真；F：黑市真 7900 往返+守卫+状态还原；G：端点 200+errcode0 或真实写回读回；H：≥8 屏各打开+数据+动作、禁恒真）。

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
- **headless 全局/原版坑（MOD-04/05/UI-04 新增）**：`Definition.lua:666` 会把 `00_env` 的 no-op `PopText` 覆盖成 UI 实现（→ `Resource` 缺 `Layer/PartUI/PartUI.lua`）导致任务链崩；`Definition.lua:260` 把 `WEB_TIME` 重置 0，无网络时需显式 `SetTime(ts)`；`BaseMap:ctor` 需全局 `Observable`（CORE-06H 已由 boot 注入）；`BaseMap.lua:3071 getStep` 目标不可达会死循环（只测可达节点/UI 寻路加循环上限）；`CalHangUpTaskRewards:getRewards` 首次返回 nil（连调两次）；UI-04 证明 MOD-06 的 EventSink `doViewEvent` 1939 次需真实 uiNode（不能用事件对象做稳定数据源）→ 演出改用逐帧 `snapshot`（qi/neili/eventCount），事件流细化留后续。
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
core/boot.py         BootRuntime：Loader 32 全局注入（含 Observable）+ 完整 User:loadRole + 网络握手/启动闸门/download_user_file_2（CORE-06/06H）
core/replay.py       FixtureStore/RecordingNet/ReplayNet/StartupChainRunner/UndefinedGlobalGuard/ReplayLogger（CORE-07）
core/fight_bridge.py 战斗系统桥（MOD-06 产物，可选）
ui/panels/           UI-02 六个核心面板（Login/MainHUD/Attr/Bag/Skill/Meridian）+ UI-03 待加 7 面板
ui/fight_view.py     战斗演出视图（FightView/FighterCard，1x/2x/跳过/自动；UI-04）
ui/fight_panel.py    FightPanel + 自绘 ResultDialog（UI-04；在 ui/ 根，不占 panels/）
fixtures/            启动链录制 fixture（6 条 JSON + README；离线回放用）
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
probes/replay/run.py   probes/meridian/run.py  probes/task/run.py  probes/map/run.py
probes/ui/fight_demo.py（UI-04）  已验收自检脚本
logs/                 运行期日志目录（CORE-07 ReplayLogger 写入；gitignore）
saves/               运行期存档目录（ignored：userdefault.json、luaTablePath/）
```

## 6.1 风险检视（2026-12-20）

`pm/risks.md` 已按代码/进度检视刷新：R2/R3/R6/R10 CLOSED，R5/R7 WATCH，R1/R4/R8/R9 OPEN；新增 R11（run_tests 未含 biwu/challenge/activity→INT-02H）、R12（探针断言含金量→MOD-09 返工 + 后续卡硬要求）、R13（文档漂移→DOC-03）、R14（6 条 PENDING 公共缺口）、R15（git 追踪 apk_*/client_* 过多）、R16（探针重复代码/硬编码路径）。详细分发见各卡「## 总头检视备注」。

## 7. 看板与记录

- 任务板：`pm/board.json`（`pm.py status / ready / show <ID> / claim <ID> --agent <name> / submit / accept / reject / gate --full / daily`）。
- 进度卡：`pm/progress/<ID>.md`；决策记录：`pm/decisions/0001-framework.md`、`0002-lua52-runtime.md`；日报：`pm/daily/<date>.md`。
- 复用清单：`pm/templates/review_checklist.md`（验收/反假绿/风险对账/派发/环境坑）；QA 开场白：`pm/templates/qa_audit_brief.md`。
- 项目工作日志：`E:/PythonProject/.workbuddy/memory/2026-12-19.md`（追加）。
