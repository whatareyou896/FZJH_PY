# UI-05Z 进度卡 · 长尾聚合收口（终极卡）

## 做了什么（六件事全做完）
1. `probes/ui/run.py` 增 `--panels all`：逐个真实执行 UI-01 默认 + A/B + lt_a..h 八探针（子进程），
   汇总 11 组项数（UI-01 29 / A 29 / B 52 / A26 / B36 / C39 / D27 / E23 / F51 / G24 / H34，累计 370 项）；
   默认无参/A/B 分支不动。A/B 项数随 UI-03H 返工已增至 29/52，故不设硬期望、只汇总真实项数。
2. `panels/__init__.py` 导出全部 35 个新 panel + 分组常量（PANEL_ORDER_A/C..H、PANELS_UI05），旧导出保留。
3. `run_tests.py` TESTS 27→28（+`ui_panels_all`，timeout 600s），`tests/test_report.md` 由全量跑覆盖更新为 28 项。
4. QA P2② 弱断言：`lt_a` 两条恒真辅助断言改真实校验（境界表官方 APK 无/解剖版有、ASP 方法数=20）；
   `lt_d` getRoom 由 `ok and r~=nil` 改校验返回房间 id/name 与入口一致；两探针项数不变（26/27）。
5. QA P2① dist 重建：`build_exe.py` 改 stage 覆盖式合入（避免 PyInstaller COLLECT 整目录删除触发 bulk-delete 守卫）
   + `BUILD_INFO.txt` 带 source commit（bd5cce6）；重建后 dist 内 bootstrap.lua:19 / 00_env.lua:114 及全 dist lua 无
   `E:/PythonProject` 硬编码；smoke.py 10 项 PASS。
6. 文档终态：`pc_client/README.md` + `shims/README.md` 同步 51 卡/done 50/150 人日/回归 28 项/0 PENDING/
   UI-05A–H+Z 全 done/dist 已重建；待办清单 A–H/Z/DOC-04 改 done，消除 R25 漂移。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/run.py --panels all` → PASS（11 组 / 370 项），rc=0
- `D:/software/python/python pc_client/run_tests.py` → PASS（28/28，280.82s），rc=0
- `D:/software/python/python pm/pm.py gate --full` → GATE PASS（28/28 + 只读区未动），rc=0
- `D:/software/python/python pc_client/packaging/smoke.py` → PASS（10/10），rc=0

## 未决 shim 缺口
- 无（0 PENDING / 10/10 done）。建议 R25（文档漂移）与 R26（dist 版本漂移）由总头在 accept 时关闭。

## 备注
- 越界：own=9（9 个 owned 文件），violations=0；659 个 packaging 构建产物经 rebase 排除（gitignore 不入库）。
- stage 目录 `dist/_stage_*` 留在 gitignore 内（不入库）；如需清理由总头决定（bulk-delete 守卫限制）。
