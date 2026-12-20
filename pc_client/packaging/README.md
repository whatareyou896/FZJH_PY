# pc_client 打包分发（INT-03 / UI-06E）

把 `pc_client` 打成 Windows 可双击运行分发（PyInstaller onedir），**自带私服**，无需另装 Python。

## 环境

- 解释器：`D:/software/python/python`（3.12，已装 lupa 2.9 / PyQt5 5.15 / PyInstaller 6.x / cryptography）
- 若 PyInstaller 未装：`D:/software/python/python -m pip install pyinstaller`

## 构建

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/build_exe.py            # 构建（客户端 + 私服，首次约几分钟 + 复制 assets）
D:/software/python/python pc_client/build_exe.py --check    # 只查前置条件
D:/software/python/python pc_client/build_exe.py --clean    # 清产物
```

产物（均被本目录 `.gitignore` 忽略，不入库）：

```
pc_client/packaging/dist/FZJHClient/
  FZJHClient.exe                 双击入口
  _internal/                     Python + lupa(lua52.pyd) + PyQt5 + Qt 插件 + shims/*.lua
  apk_decrypted/assets/          原版 Lua 源码树（只读复制，启动主界面所需）
  apk_official_decrypted/assets/ GameHost 默认 assets（core/boot.py DEFAULT_ASSETS，缺此 status=error）
  assets/                        INT-04 图标/地图产物（可选，UI 纯文本降级兜底）
  jhserver/                     最小私服运行集（源码模式 launcher 定位；排除 client_fz/data 等）
  server/
    FZJHServer.exe               冻结私服（UI-06E，自带 _internal/jhserver 运行资源）
    _internal/jhserver/          fz_boot_server.py / fz_api / boot_templates / 配置 json
  BUILD_INFO.txt                 source_commit（源码版本标记）
```

## 运行（双击 / 自动起服）

- **双击 `dist/FZJHClient/FZJHClient.exe`** 即启动到主界面（实测 ~2s，<5s）。
- 客户端启动时会由 `packaging/launcher.py` **自动管理私服 127.0.0.1:7900**：
  - 7900 已在监听 → 直接复用，**不杀别人的进程**；
  - 空闲 → 冻结模式优先起同目录 `server/FZJHServer.exe`（`--port 7900 --no-relay --no-snapshot`）；
  - 冻结后 `sys.executable` 就是 FZJHClient.exe 本身，**绝不拿它当 python 起脚本**；
  - 找不到 FZJHServer.exe 时给出可读错误（可用环境变量 `FZJH_PYTHON=<python.exe>` +
    同目录 `jhserver/fz_boot_server.py` 兜底，或手动起服后重启客户端）。
- 客户端退出时**只停它自己拉起的私服**（复用他人的私服保持运行），7900 随之释放。
- 自检：设 `QT_QPA_PLATFORM=offscreen` 后运行 `FZJHClient.exe --smoke`，打印 SMOKE PASS 并退出（rc=0）。

> 源码模式（直接用 `D:/software/python/python pc_client/packaging/main.py`）行为不变：仍用
> `sys.executable` 起 `jhserver/fz_boot_server.py`；`lt_gui_boot.py` 不回归。

## 验收（verify）

```bash
D:/software/python/python pc_client/probes/ui/lt_gui_frozen.py   # UI-06E 冻结 exe 自动起服（rc=0，两轮 PASS）
D:/software/python/python pc_client/probes/ui/lt_gui_boot.py     # UI-06A 源码模式不回归
D:/software/python/python pc_client/packaging/smoke.py           # INT-03 产物/冻结启动冒烟
```

`lt_gui_frozen.py` 校验：产物齐全、BUILD_INFO source_commit、dist 内 `*.lua` 无
`E:/PythonProject` 硬编码；7900 关闭状态下跑 frozen `--smoke` → rc=0 + SMOKE PASS、
期间 7900 曾监听且出现 FZJHServer.exe（自证自起）、退出后 7900 释放且无残留、
jhserver 状态快照还原、两轮一致 PASS。产物缺失时需先跑 `build_exe.py`。

## 设计说明

- PyInstaller onedir：冻结后 `core.loader.ROOT` = exe 同级目录，故把 `apk_decrypted/assets` 放 exe 同级即可被启动链按相对路径命中（无需硬编码绝对路径）。
- shims 与 bootstrap/constants/role_bootstrap.lua 用 `--add-data` 收进 `_internal`，`loader.py` 通过 `__file__` 推导 `CLIENT_DIR=_internal` 命中。
- assets / jhserver 只读复制、不写回 APK；不入库由调用方按 `.gitignore` 控制体积。
- 两份 assets 都要随包：`apk_decrypted/assets`（loader 默认）与 `apk_official_decrypted/assets`
  （`core/boot.py:43` GameHost 默认），冻结后 `ROOT=exe 同级`，缺任一都会导致启动链失败。
- FZJHServer.exe 由 `packaging/server_entry.py` 冻结：以 `runpy.run_path` 执行包内
  `fz_boot_server.py`（保留其 `__file__` → `HERE` → boot_templates/fz_api/fz_crypto 相对定位），
  CLI 参数原样透传；资源用 `--add-data` 收进 `server/_internal/jhserver`。
- 所有合入用 `copytree(dirs_exist_ok=True)` 覆盖式，不整目录删除（避开 bulk-delete 守卫）。
