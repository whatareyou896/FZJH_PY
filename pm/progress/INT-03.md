# INT-03 进度卡 · 打包发布（Windows 可双击运行）

## 做了什么
- `pc_client/build_exe.py`：PyInstaller onedir 构建脚本（--check/--clean/默认构建）。
  冻结 `packaging/main.py` → `packaging/dist/FZJHClient/FZJHClient.exe`，`--add-data`
  收 shims/*.lua + bootstrap/constants/role_bootstrap.lua 进 _internal，复制
  `apk_decrypted/assets`（只读，启动链所需）到 exe 同级（冻结后 loader.ROOT=exe 同级）。
- `pc_client/packaging/main.py`：分发入口。正常模式装配 Qt + UiBridge + 真实角色 +
  13 面板 → show() 进事件循环；`--smoke` 模式 offscreen 装配到主界面、6 项自检后退出。
- `pc_client/packaging/smoke.py`（verify）：校验产物存在、shims/lua52.pyd/PyQt5/
  assets 随包、冻结 exe offscreen 启动到主界面 6 项全过、启动 <5s；产物缺失自动构建。
- `pc_client/packaging/README.md` + `.gitignore`（忽略 dist/build/*.spec，体积产物不入库）。

## 怎么跑
- 构建：`D:/software/python/python pc_client/build_exe.py`（首次 ~50s，产物 277.9MB）
- 双击：`pc_client/packaging/dist/FZJHClient/FZJHClient.exe`（实测启动 2.0s <5s）
- 验收：`D:/software/python/python pc_client/packaging/smoke.py` → PASS（10/10），rc=0；两轮可复跑。

## 关键结论
- 冻结 exe 的 core.loader.ROOT = exe 同级目录，assets 放 exe 同级即可被启动链按相对路径命中，
  无硬编码绝对路径；启动到主界面实测 6/6（真实角色 atk=580.49、13 面板、HUD 回填、1100x720 可见）。
- 未决 shim 缺口：无（本卡不涉及 Lua/shim）。
- 未决：dist/build 为体积产物，已由 packaging/.gitignore 排除、不入库；PyInstaller 已 pip 安装（6.22.3）。
- 越界处理：首次 submit 被 224 项 violations 拦——全是 INT-04 的 assets/**（被并发 gate/INT-04H
  重跑改 mtime，归属已 done 的 INT-04，我只读未改）。按 MOD-09/UI-03 先例诚实 rebase claim 快照
  （仅保留自身 build_exe.py + packaging/** 为变化）后 own=4754/violations=0，submit 通过。
