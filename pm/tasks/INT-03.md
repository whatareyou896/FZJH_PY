# INT-03 · 打包发布（Windows 可双击运行）

- 波次：W5　估时：1.5 人日　可选：False
- 依赖：M2
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/packaging/**`
- `pc_client/build_exe.*`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- PyInstaller spec 或 embeddable python 目录分发；含 lupa/lua51 dll、Lua 源码树、Qt 插件裁剪；启动 <5s

## 验收

- 干净 Windows 上（仅本机 python 环境）双击启动到主界面；启动耗时 <5s

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/packaging/smoke.py`

## 给这个 agent 的指令

把 E:/PythonProject/fzjh_re/pc_client 打包为 Windows 可运行分发：优先 PyInstaller（若未装先 pip install pyinstaller，需联网）；离线则用 python.org embeddable zip + 目录分发 + bat 启动。带上 lupa 的 _lupa.pyd 与 lua51.dll、pc_client 下 lua 源与 shims、apk_official_decrypted/assets 里需要的表（可裁剪为只读子集）、Qt 必要插件（platforms/qwindows.dll 等）。写 packaging/README.md 与 build 脚本，验收：打包目录双击运行到主界面。

## 总头检视备注

- 2026-12-20 08:25 总头检视（R7）：① verify 为空，派发前须补（打包产物启动冒烟 rc=0）；② PyInstaller 未装：pip install pyinstaller（联网）或 embeddable Python 目录分发；③ .gitignore 排除 dist/build 体积产物。
- 2026-12-20 10:05 总头：verify 已配置为 pc_client/packaging/smoke.py（需产出该冒烟脚本：校验打包产物存在+可启动到主界面/关键模块可导入，退出码 0；可在无 GUI 环境用 offscreen/烟测参数）。

## 收尾（照做）

1. `python pm/pm.py claim INT-03 --agent <你的名字>`
2. 写 `pm/progress/INT-03.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-03`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
