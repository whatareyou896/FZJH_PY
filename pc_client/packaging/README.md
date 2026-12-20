# pc_client 打包分发（INT-03）

把 `pc_client` 打成 Windows 可双击运行分发（PyInstaller onedir）。

## 环境

- 解释器：`D:/software/python/python`（3.12，已装 lupa 2.9 / PyQt5 5.15 / PyInstaller 6.x）
- 若 PyInstaller 未装：`D:/software/python/python -m pip install pyinstaller`

## 构建

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/build_exe.py            # 构建（首次约 40s + 复制 assets）
D:/software/python/python pc_client/build_exe.py --check    # 只查前置条件
D:/software/python/python pc_client/build_exe.py --clean    # 清产物
```

产物（均被本目录 `.gitignore` 忽略，不入库）：

```
pc_client/packaging/dist/FZJHClient/
  FZJHClient.exe                 双击入口
  _internal/                     Python + lupa(lua52.pyd) + PyQt5 + Qt 插件 + shims/*.lua
  apk_decrypted/assets/          原版 Lua 源码树（只读复制，启动主界面所需）
  assets/                        INT-04 图标/地图产物（可选，UI 纯文本降级兜底）
```

## 运行

- 双击 `dist/FZJHClient/FZJHClient.exe` → 启动到主界面（实测 ~2s，<5s）。
- 自检：设 `QT_QPA_PLATFORM=offscreen` 后运行 `FZJHClient.exe --smoke`，打印 6 项自检并退出（rc=0）。

## 验收（verify）

```bash
D:/software/python/python pc_client/packaging/smoke.py
```

`smoke.py` 校验：产物存在、shims/lupa lua52.pyd/PyQt5/assets 随包、冻结 exe offscreen 启动到主界面 6 项全过、启动 <5s，退出码 0。产物缺失时会自动调用 `build_exe.py` 构建。

## 设计说明

- PyInstaller onedir：冻结后 `core.loader.ROOT` = exe 同级目录，故把 `apk_decrypted/assets` 放 exe 同级即可被启动链按相对路径命中（无需硬编码绝对路径）。
- shims 与 bootstrap/constants/role_bootstrap.lua 用 `--add-data` 收进 `_internal`，`loader.py` 通过 `__file__` 推导 `CLIENT_DIR=_internal` 命中。
- assets 只读复制、不写回 APK；不入库由调用方按 `.gitignore` 控制体积。
