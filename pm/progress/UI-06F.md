# UI-06F 进度卡 · 真实入口挂载 51 面板（分组导航）+ 重打包

## 做了什么
- `pc_client/packaging/main.py`：`_build_window` 从硬编码 13 面板改为 `build_all_panels(host, win)` + `PANEL_GROUPS` 按分组挂载全部 **51 面板 / 11 分组**（核心 A 6 + 核心 B 7 + 战斗演出 3 + 长尾 A–H 35）；先建空窗口（dialog_core 需要 parent），再按工厂 spec 组装。--smoke 断言更新为 51 面板/11 分组/清单一致/长尾面板 show 不崩/wiring 生效。
- 接线断言用只读 hud 导航（`navigate_requested.emit('bag')`）验证「接线已建立 + 动作可用」，不改真实存档；会改角色状态的长尾动作留给探针（临时档）验证。
- 新增 `pc_client/probes/ui/lt_gui_realapp.py`：直接调用真实打包入口 `_build_window(game_host=临时档 GameHost, use_server=False)`，不借探针自建窗口；两轮断言 51/11/清单一致/核心 13/长尾 38 面板逐个 show/wiring 含核心+长尾动作/11 分组均有面板。
- `pc_client/packaging/smoke.py`：冻结 exe --smoke 输出新增「面板注册（51）」断言；注释更新。
- 根 `README.md`：桌面客户端段改为「51 面板 11 分组、源码入口与双击 exe 一致」，总述改为 58 卡全 done。
- 重打包 `pc_client/build_exe.py`（PyInstaller onedir，含 51 面板入口）并重验冻结 exe --smoke。

## 怎么跑
- `QT_QPA_PLATFORM=offscreen D:/software/python/python pc_client/probes/ui/lt_gui_realapp.py` → **25 项 PASS**，两轮一致，rc=0。
- `QT_QPA_PLATFORM=offscreen D:/software/python/python pc_client/packaging/main.py --smoke` → **16/16 PASS**（online，真私服 7900，atk=533.74/lv=50/name），rc=0。
- 冻结 exe：`D:/software/python/python pc_client/packaging/smoke.py` → 含 51 面板断言（重打包后复跑）。
- 不回归：lt_gui_boot 12、lt_gui_panels 77、lt_gui_longtail 128、run_tests.py 全量。

## 未决 shim 缺口
- 无（pm.py shims 10/10 done，0 PENDING）。

## 备注
- 关键坑：wire_all 只连线不记录动作，wiring_actions 需信号 emit 才增长；真实 exe 里只 emit 只读 hud 导航，避免污染真实存档。
- 私有 CORE-08 已把 mod_fight/meridian/biwu 3 条 PENDING 合并，10_cc/50_net/boot 生效；本卡未改公共 shim。
