# UI-06F · 阶段1补·真实入口 main.py 挂载全量 51 面板（分组导航）+ 重打包验证

- 波次：W7　估时：0.2 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/packaging/main.py`
- `pc_client/packaging/smoke.py`
- `pc_client/probes/ui/lt_gui_realapp.py`
- `README.md`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- packaging/main.py：用 ui.panels.build_all_panels(host=host, win=win) + PANEL_GROUPS 以分组导航（win.add_group/分组）挂载全部 51 面板（核心 A 6 + 核心 B 7 + 战斗演出 3 + 长尾 A–H 35），替换硬编码 13 面板表；--smoke 断言更新为 51 面板 + 分组数 + 至少 1 个长尾面板存在且 wiring 动作可用（panel_wiring 接线 + 长尾 wired 数>0）
- probes/ui/lt_gui_realapp.py：不借助探针自建窗口，直接调用 packaging/main.py 的 _build_window 验证真实入口：51 面板/分组/长尾面板 show 不崩/wire_all 生效
- 重打包 dist（build_exe.py）并验证冻结 exe --smoke PASS（含 51 面板）；README 的桌面客户端说明更新（原写 13 面板）

## 验收

- lt_gui_realapp.py PASS：真实入口注册 51 面板（分组数=11）、抽查长尾面板 show 不崩、host.wiring_actions 含核心+长尾动作
- main.py --smoke offscreen PASS（51 面板）；重打包后冻结 FZJHClient.exe --smoke PASS
- 不回归：lt_gui_boot 12 项、lt_gui_panels 77 项、lt_gui_longtail 128 项

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/lt_gui_realapp.py`

## 给这个 agent 的指令

阶段1 集成补卡（0.2g）：最终复盘发现真实入口 packaging/main.py 仍只挂载 13 个核心面板（硬编码 panels 列表），UI-06B 的 PANEL_GROUPS/ALL_PANELS=51 与 UI-06D 的 wire_longtail 只在探针/e2e_gui 自建窗口里生效——真实双击 exe 看不到 35 个长尾面板。修法：改 pc_client/packaging/main.py 用 `from ui.panels import build_all_panels, PANEL_GROUPS`，在 MainWindow 中按分组 add_group 挂载全部 51 面板（构造 build_all_panels(host=host, win=win)，若需 win 先建空窗口再逐个 add）；--smoke 断言更新：面板注册=51、分组=11、至少抽查 1 个长尾面板（如 shenbing）存在并可 show、wire_all 后 host.wiring_actions 同时含核心与长尾动作（可用 host.wiring_actions 长度/内容检查）；保留退出停自有私服逻辑。新增 pc_client/probes/ui/lt_gui_realapp.py（offscreen：导入 packaging.main._build_window 或等价真实入口函数，断言 51 面板/11 分组/长尾面板 show 不崩/wiring 生效，两轮一致 RESULT: PASS）。更新 packaging/smoke.py（若断言 6/10 项含“13 面板/主界面”改为 51，保持 rc=0）；重跑 pc_client/build_exe.py 重建 dist，验证冻结 FZJHClient.exe --smoke PASS（用 QT_QPA_PLATFORM=offscreen，子进程；注意 launcher 会自动起 FZJHServer.exe，跑后确认 7900 释放），更新根 README.md「运行桌面客户端」段（13 面板→51 面板分组 + 自动起私服 + 双击 exe 说明）。只改 4 个 owned 文件；不要改面板/ wiring/game_host。自检 D:/software/python/python pc_client/probes/ui/lt_gui_realapp.py（另跑 main.py --smoke、冻结 exe --smoke）。

## 总头检视备注

- 2026-12-20 16:45 总头开卡（R28）：最终复盘发现——probes/e2e 各自 build_all_panels 建 51 面板窗口，但真实入口 main.py 仍是 UI-06A 的 13 面板表 → 双击 exe 看不到 35 个长尾面板且 wire_longtail 找不到面板。修 main.py 挂载 51 面板并重打包验证。

## 收尾（照做）

1. `python pm/pm.py claim UI-06F --agent <你的名字>`
2. 写 `pm/progress/UI-06F.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06F`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
