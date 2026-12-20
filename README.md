# FZJH_PY

> **目标**：用 Python 宿主直接运行原版《我叫江湖》Lua 逻辑，复现本地私服、角色存档、战斗、玩法模块和桌面界面；不逐行翻译 100 万行 Lua。

本仓库把原版 Cocos2d-x + Lua 客户端拆成两条交付线：

- `pc_client/`：Python + lupa + Lua 5.2 + PyQt5 的桌面宿主，可无头执行原版 Lua，也可通过桌面界面运行。
- `jhserver/`：只监听本机的 Python 私服，提供启动握手、账号存档、商店、任务、家园、活动、战斗回报等接口。

当前开发基线是以解密后的原版 APK Lua 资源为准；核心模块可复用原版逻辑，Python 主要负责运行时、网络、存档、主循环与界面。

仓库内存在多套解密资源快照，入口需要区分：

- `pc_client/core/loader.py` 默认读取 `apk_decrypted/assets/`，这是无头运行时和通用探针的默认资源树。
- `pc_client/core/boot.py` 默认读取 `apk_official_decrypted/assets/`，用于完整启动链和官方资产口径校验。
- `pc_client/build_exe.py` 打包 `apk_decrypted/assets/` 到桌面可执行目录。

本文中约 **4,292 个 Lua 文件、超过 103 万行** 对应解密资产口径；具体入口请以相应脚本的 `assets` 参数为准。

## 项目状态

截至最近一次项目看板记录：

| 指标 | 状态 |
|---|---|
| 完成卡片 | 57 / 58 张（阶段1 已完成；UI-06F 0.2g 集成补卡待做） |
| 完成人日 | 155.7 / 155.9 |
| 回归套件 | 29 / 29 项通过 |
| UI 聚合探针 | 11 组、370 项通过 |
| Shim 缺口 | 0 项待合并（10 / 10 已完成） |
| Lua 运行时 | Lua 5.2（兼容 5.1 API 垫片） |
| 桌面框架 | PyQt5 offscreen / Windows 打包 |
| 私服默认端口 | `127.0.0.1:7900` |
| 家园专用探针端口 | `127.0.0.1:7917` |

角色、装备、武学、经脉、任务、地图挂机、战斗、录制回放、存档、比武、家园、活动、挑战/梦境/传承、UI 长尾界面与**阶段 1（GameHost 真实登录链/51 面板控制器接线/GUI 点击流 E2E/冻结 exe 自带私服/真实入口挂载 51 面板分组导航）**均已完成，全部 58 张卡 done。验收与最新回归记录见 `pm/HANDOFF.md`、`pm/board.json` 和 `pc_client/tests/test_report.md`。

> 本仓库包含逆向和资源研究产物，只用于本地研究、兼容和离线运行。不要用私服访问官方账号、官方服务器或其他人的存档。

## 技术路线

### 为什么不重写 Lua

解密资产包含约 **4,292 个 Lua 文件、超过 103 万行代码**。逐行翻译为 Python 的成本和回归风险都很高，因此采用：

```text
Python 宿主
  ├─ lupa.lua52 / LuaRuntime
  ├─ 7 层公共 shim
  ├─ 原版 assets/src 与 assets/res
  ├─ HTTP / 加解密 / 签名
  ├─ 本地 JSON 存档
  ├─ 主循环与协程调度
  └─ PyQt5 桌面界面
```

Python 不复制战斗、属性、任务、武学等公式，而是加载原版 Lua 模块并补齐缺失的 Cocos、third-party、存储、网络与全局对象。

### Lua 运行时

运行时入口是 `pc_client/core/loader.py`：

```text
00_env.lua      目录、常量、Lua 5.1 API 垫片、基础全局
10_cc.lua       Cocos/ccui 无头对象、调度器、设备与资源桩
20_third.lua    inherit、json、http、rx、async 等 third 库
30_helper.lua   原版 app.Helper
40_storage.lua  DataBase、UserDefault、文件与存储桩
50_net.lua      XMLHTTPRequest、会话密钥、响应签名
60_bus.lua      协程池、阻塞栈、事件与主循环桥
```

默认使用 Lua 5.2。原版协程和 `xpcall` 的 yield 语义使 Lua 5.1 容易越过 C 调用边界，因此保留：

```bash
PC_LUA_RUNTIME=51 python pc_client/core/loader.py
```

只用于与旧运行时对照，不作为默认运行方式。

## 一、整体架构

### 客户端启动链

```text
Python BootRuntime
  -> LuaRuntime + 7 层 shim
  -> 注入 Loader.lua 所需全局
  -> exchange_publickey
  -> get_token / get_time / getWebConfig / get_partition_list2
  -> download_user_file_2
  -> Role:init / User:loadRole
  -> 进入角色、任务、战斗或 PyQt 面板
```

启动和登录逻辑由 `pc_client/core/boot.py` 实现；网络、存档和启动接口可分别独立测试。

### 网络协议

- HTTP 前缀：`/api/v5/`
- 握手：`POST /api/service/exchange_publickey`
- 会话容器：`JHHU02` 和 `FZJH03`
- 会话密钥：每次握手生成 FZJH03 会话密钥
- AES：AES-256-CBC，带项目约定的 JHHU02/FZJH03 魔数和填充
- 响应签名：校验 `time + nonce + response + T_TOKEN` 的 MD5
- 默认网络边界：只允许本机地址

私服实现位于 `jhserver/fz_boot_server.py` 和 `jhserver/fz_api/`。未实现接口默认可以给宽容或不实现应答，生产或排障模式可改为严格模式。

**零外发约束**：私服默认不转发官方服务器，不自动把真实账号、存档或身份头发送到官方地址。只有显式配置中继时才可能访问外部；正常使用和回归测试都应保持 `--no-relay`。

### 存档

原版角色对象位于 Lua 内存中，落盘入口是 `app.DataBase`：

```text
Role:getData()
  -> DataBase:setData("RoleData", ...)
  -> JMForLua 加密
  -> pc_client/saves/ 或私服状态文件
```

支持：

- JSON 存档往返
- `DataBase:getLuaTable/setLuaTable`
- PC 备份 ZIP 导入导出
- 正式账号 ZIP 的部分兼容解析
- 私服角色作用域：角色、账号、世界状态分离

真实存档格式和账号迁移仍可能受上游格式变化影响；应先备份，再运行导入或存档迁移。

## 二、目录地图

```text
.
├─ pc_client/                 Python/Lua 宿主与桌面 UI
│  ├─ core/                   loader、storage、net、boot、loop、replay、e2e
│  ├─ shims/                  Lua 运行时垫片
│  ├─ probes/                 各子系统可执行自检
│  ├─ ui/                     PyQt5 主窗口、面板、控件与战斗演出
│  ├─ fixtures/               启动链录制与回放数据
│  ├─ assets/                 从 APK 解包出的图标、头像、地图与音频
│  ├─ packaging/              PyInstaller 构建入口、冒烟测试和产物配置
│  ├─ run_tests.py            28 项串行回归套件
│  └─ README.md               PC 客户端实现细节
├─ jhserver/                  本机私服、账号、存档和功能模块
│  ├─ fz_boot_server.py       私服入口和启动接口
│  ├─ fz_api/                 约 47 个功能模块的路由实现
│  ├─ client_fz/              近原版明文 Lua 客户端
│  ├─ data/                   私服运行状态，默认忽略 Git
│  └─ 安装说明.md             手机 Termux 部署说明
├─ pm/                        任务看板、所有权、验收和进度管理
├─ reports/                   游戏系统逆向报告和差异清单
└─ README.md                  本文档
```

以下目录通常是运行产物，不应手工提交：

```text
pc_client/saves/
pc_client/logs/
jhserver/data/
jhserver/saves/
jhserver/backups/
jhserver/boot_log.txt
fzjh_suite.lock
```

## 三、快速开始

### 环境要求

桌面开发环境建议：

- Python 3.10+
- `lupa`
- `PyQt5`
- `requests`
- `Pillow`
- `cryptography`
- Windows 可选：PyInstaller

项目也依赖仓库内解密资源和私服资源，因此不要只复制单个 `pc_client/` 或 `jhserver/` 到其他位置运行。

### 安装依赖

```bash
python -m pip install lupa PyQt5 requests Pillow cryptography
```

如果需要打包 Windows 可执行文件：

```bash
python -m pip install pyinstaller
```

依赖版本和官方证书、缓存状态可能随环境变化；遇到缺失包时先以当前解释器为准：

```bash
python -c "import lupa, PyQt5, requests, PIL, cryptography; print('dependencies ok')"
```

### 启动本机私服

Linux、macOS 或 Git Bash：

```bash
cd jhserver
python fz_boot_server.py --port 7900 --no-relay
```

Windows 可直接使用：

```bat
jhserver\start_local.bat
```

仓库中的 [jhserver/start_local.sh](jhserver/start_local.sh) 会选择可用 Python、启动前尝试创建快照，并以 `--no-relay` 运行私服：

```bash
cd jhserver
./start_local.sh
```

私服正常监听：

```text
http://127.0.0.1:7900/
```

不要把私服监听地址暴露到公网。手机或局域网部署应另外审计防火墙、身份隔离和存档权限。

### 装配 Lua 运行时

从仓库根目录运行：

```bash
python pc_client/core/loader.py
```

预期关键标志：

```text
lua runtime  : Lua 5.2
globals check: ...
RESULT: PASS
```

需要完整启动到角色：

```bash
python pc_client/probes/boot/run.py
```

该探针会自动启动或复用本机私服，并执行登录闸门和 `User:loadRole`。

### 运行桌面客户端

`pc_client/packaging/main.py` 通过 `ui.game_host.GameHost`（BootRuntime 装配→握手→启动闸门→create_role→下载存档→loadRole）登录/建角并回填真实角色，`packaging/launcher.py` 自动拉起/复用本机私服 7900（已开复用、退出只停自有；冻结 exe 用同目录 `server/FZJHServer.exe`）。真实入口经 `ui.panels.build_all_panels` + `PANEL_GROUPS` **按分组挂载全部 51 面板（11 组：核心 A/B + 战斗演出 + 长尾 A–H）**，面板信号经 `ui/panel_wiring.py`（含长尾 hook）接原版模型真实动作，源码入口与双击 exe 完全一致。源码模式可运行：

```bash
python pc_client/packaging/main.py
```

无显示器或 CI 环境：

```bash
QT_QPA_PLATFORM=offscreen python pc_client/packaging/main.py --smoke
```

### 打包 Windows 可执行文件

先检查前置条件：

```bash
python pc_client/build_exe.py --check
```

构建：

```bash
python pc_client/build_exe.py --clean
```

验证打包产物（必要时会先自动构建）：

```bash
python pc_client/packaging/smoke.py
```

产物位于：

```text
pc_client/packaging/dist/FZJHClient/
```

`onedir` 分发包包含：

```text
FZJHClient.exe
_internal/      # Python、lupa、PyQt5、Qt 插件、shim
apk_decrypted/  # 原版 Lua 资源
assets/         # 解包后的 UI 资源
```

不要把 `dist/`、`build/` 或 `.spec` 临时文件提交到仓库。
当前构建采用 PyInstaller `onedir`；构建脚本通过 stage 目录覆盖式合入，并在 `BUILD_INFO.txt` 记录源提交，避免重建时先删除旧产物。

## 四、验证与回归

### 全量回归

在仓库根目录串行执行：

```bash
python pc_client/run_tests.py
```

查看任务列表：

```bash
python pc_client/run_tests.py --list
```

查看所有 UI 面板组：

```bash
python pc_client/probes/ui/run.py --panels all
```

只运行指定探针：

```bash
python pc_client/run_tests.py --only net boot
python pc_client/run_tests.py --only ui ui_panels_a ui_panels_b ui_panels_all
```

套件当前包含 28 项：

```text
storage → cc → bus → net → third → role → skill → boot
→ fight → replay → meridian → task → map → biwu
→ challenge → activity → homeland → e2e → assets_extract
→ ui → ui_panels_a → ui_panels_b → ui_panels_all → ui_fight_demo
→ core_loader → lua_host → role_host → core_loop
```

判定规则：

- 子进程退出码必须为 `0`
- 输出不得包含 `RESULT: FAIL`
- 任一失败，套件整体退出码为 `1`
- 套件互斥锁冲突或端口被占用，退出码为 `2`

套件会保护运行状态、网络 fixture、资源目录和私服存档；正常退出后应尽量还原运行前快照。

报告覆盖写入：

```text
pc_client/tests/test_report.md
```

最近一次记录：**28 项通过，0 项失败**。该记录包含 UI 聚合项 `ui_panels_all`，逐组执行 UI-01、A/B 和 UI-05A–H，共 11 组、370 项断言；套件总项数是 28，不是 370。

### 单项探针

| 区域 | 命令 |
|---|---|
| 存档 | `python pc_client/probes/storage/run.py` |
| Cocos 无头 | `python pc_client/probes/cc/run.py` |
| 协程/事件 | `python pc_client/probes/bus/run.py` |
| 网络握手 | `python pc_client/probes/net/run.py` |
| 启动登录 | `python pc_client/probes/boot/run.py` |
| 角色物品 | `python pc_client/probes/role/run.py` |
| 武学技能 | `python pc_client/probes/skill/run.py` |
| 经脉神兵 | `python pc_client/probes/meridian/run.py` |
| 任务 | `python pc_client/probes/task/run.py` |
| 地图挂机 | `python pc_client/probes/map/run.py` |
| 战斗 | `python pc_client/probes/fight/run.py` |
| 比武 PVP | `python pc_client/probes/biwu/run.py` |
| 家园 | `python pc_client/probes/homeland/run.py` |
| 活动商城 | `python pc_client/probes/activity/run.py` |
| 挑战梦境 | `python pc_client/probes/challenge/run.py` |
| 录制回放 | `python pc_client/probes/replay/run.py` |
| UI 框架 | `python pc_client/probes/ui/run.py` |
| UI 组 A | `python pc_client/probes/ui/run.py --panels A` |
| UI 组 B | `python pc_client/probes/ui/run.py --panels B` |
| UI 全部面板组（11 组） | `python pc_client/probes/ui/run.py --panels all` |
| 战斗演出 | `python pc_client/probes/ui/fight_demo.py` |

UI-05 长尾探针也可单独运行：`lt_a_cultivation.py`（武学养成）、`lt_b_homeland.py`（家园）、`lt_c_pvp.py`（比武）、`lt_d_challenge.py`（挑战梦境）、`lt_e_collection.py`（图鉴棋牌）、`lt_f_economy.py`（经济）、`lt_g_misc.py`（社交杂项）、`lt_h_sweep.py`（弹窗扫尾）。`--panels all` 会将这些探针与 UI-01、A、B 合计执行 11 组。

需要私服的探针会监听本机端口；不要同时并行运行多个相同端口的探针。

## 五、主要系统实现

| 模型域 | 原版入口 | 私服侧实现 |
|---|---|---|
| 角色与属性 | `Role.lua`、`Role_Attr.lua`、属性模块 | `role_data.py`、存档作用域 |
| 装备与背包 | `Role_Item.lua`、物品模型 | `items_currency.py` |
| 武学技能 | `Role_Skill.lua`、`Skill.lua`、招式表 | `self_created_skill.py` |
| 经脉神兵 | `Meridian/`、`ShenBing/` | `meridian.py`、`shenbing.py` |
| 战斗 | `FightSystem/` | 固定种子无头战斗、PVP 回报 |
| 地图任务挂机 | `models/map/`、`HangUpTask/`、任务表 | `challenge_map.py`、`misc_daily.py` |
| 比武论剑 | `BiWu/`、PVP 回放 | `biwu.py` |
| 家园生活 | 家园、家具、地皮、仆人模型 | `homeland_*.py` |
| 活动商城 | 活动表、商店、钱包、邮件 | `activities.py`、`action_festival.py`、`shop_store.py`、`wallet.py` |
| 梦境传承挑战 | 梦境、传承、挑战地图模型 | `dream_world.py`、`challenge_map.py` |
| UI 长尾 | 图鉴、棋牌、经济、社交、称号皮肤和通用弹窗 | `ui/panels/`、`probes/ui/lt_*.py` |

系统逻辑报告位于 `reports/`：

- `游戏逻辑总览.md`
- `角色属性系统.md`
- `战斗系统.md`
- `武学技能系统.md`
- `经济物品系统.md`
- `任务地图挂机系统.md`
- `活动与长线系统.md`
- `官服与私服差异清单.md`
- `更新包与APK对照表.md`
- `逆向勘察报告.md`

## 六、项目管理与贡献流程

仓库内提供轻量任务看板 `pm/`：

```text
任务卡：pm/tasks/
进度卡：pm/progress/
状态源：pm/board.json
所有权：pm/ownership.json
风险与决策：pm/risks.md、pm/decisions/
```

常用命令：

```bash
python pm/pm.py status
python pm/pm.py ready
python pm/pm.py show CORE-04
python pm/pm.py verify MOD-06
python pm/pm.py gate --full
```

当前看板 **51/51 卡片已完成**。任务卡和验收流程留作项目记录及后续维护的参考。

任务约束：

1. 一张任务卡一次只有一个在途写者。
2. 每张任务卡只能修改自己的 `owned_paths`。
3. 提交前至少存在进度卡和可执行验收命令。
4. 公共 `pc_client/shims/*.lua` 缺口只由 core 任务合并。
5. 模块发现缺口时写到 `pc_client/shims/requests/mod_<模块>.lua`。

详细流程见 `pm/README.md`。

## 七、已知限制与风险

- **不是官方客户端替代品**：本项目依赖解密资源、私服接口和逆向资料，不保证与官方服务器或官方存档完全兼容。
- **存档语义可能不同**：私服当前以客户端数据为主线，并对钱包、背包、继承等字段做投影或净化，部分字段重启后可能回到私服账本值。
- **资源版本可能混合**：APK、更新包、本地包不是同一快照。数值和接口应以当前 APK 解密基线为准；旧资源只用于历史对照。
- **部分 UI 是功能级实现**：不是像素级复刻，也不保证所有弹窗、动画和原版资源都已接入。
- **私服不是生产级安全服务**：不要监听公网，不要存放真实凭据，不要将身份头或官方账号保存到仓库。
- **并发私服探针会互相影响**：`7900` 和 `7917` 的探针应串行运行。回归套件内置互斥锁和端口门禁。
- **生成目录会变化**：存档、日志、锁文件、构建产物、解包资源都可能随运行产生，提交前应检查 Git 状态。

安全边界和服务端默认行为见：

- `jhserver/fz_boot_server.py` 顶部说明
- `jhserver/安装说明.md`
- `pm/risks.md`
- `.gitignore`

## 八、移动端离线部署

`jhserver/安装说明.md` 描述了 Android/Termux 部署方式：

1. 安装 Termux 和离线 APK。
2. 将私服包和离线 Python 包复制到手机。
3. 在 Termux 中执行 `install.sh` 和 `start.sh`。
4. 确保 APK 已将域名指向本机 `127.0.0.1:7900`。

手机使用时应限制 Termux 的后台清理和网络权限，并避免把存档或设备身份文件传到公共云盘。

## 参考文档

- PC 客户端：`pc_client/README.md`
- 私服安装：`jhserver/安装说明.md`
- Shim 约定：`pc_client/shims/README.md`
- Fixture 格式：`pc_client/fixtures/README.md`
- 打包说明：`pc_client/packaging/README.md`
- 项目交接：`pm/HANDOFF.md`
- 工作量与路线：`reports/Python客户端重构-工作量估算与Agent分工.md`
