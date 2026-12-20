# UI-06C · 阶段1·GUI 点击流 E2E + 回归第 29 项

- 波次：W7　估时：0.8 人日　可选：False
- 依赖：UI-06A, UI-06B
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/core/e2e_gui.py`
- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- core/e2e_gui.py：offscreen QTest 点击流：起私服 7900→GameHost 登录建角→主窗口真实角色→接任务→地图移动→挂机 60s→商店购买→战斗入口(FightRunner)→存档上传→重启重建 host→下载存档→money/items/skills 一致（沿用 e2e.py 的状态快照/还原/守卫）
- run_tests.py TESTS 28→29（+e2e_gui，timeout 足够）+ test_report.md 更新

## 验收

- e2e_gui.py rc=0 RESULT: PASS，两轮一致
- run_tests.py 29/29 PASS rc=0；跑后 7900 释放、jhserver 状态还原、无临时残留

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/core/e2e_gui.py`

## 给这个 agent 的指令

阶段 1 第三张卡（依赖 UI-06A、UI-06B 验收后）。新增 pc_client/core/e2e_gui.py：在 offscreen 下用 QTest/Qt 事件驱动真实 GUI 点击流（不是直接调 python API 绕过界面）：launcher/ensure 私服 7900 → GameHost 登录建角 → MainWindow 显示且 HUD 为真实角色 → 任务面板接/交 → 地图移动/挂机计时 60s → 商店购买扣款入包 → 战斗入口（FightRunner/FightPanel 至少 1 场）→ 存档上传 upload_user_file_3 → 销毁并重建 GameHost 下载存档 → 核对 money/items/skills 一致；状态快照+finally 还原、socket 守卫仅 127.0.0.1、只连 7900（参考 core/e2e.py 与 probes/ui/run.py 的 offscreen 写法）。在 pc_client/run_tests.py 的 TESTS 增 e2e_gui（第 29 项，timeout 充足，preserve_state=True / 端口管理参考 e2e 项），更新 tests/test_report.md。只改 owned_paths 3 个文件。自检 D:/software/python/python pc_client/core/e2e_gui.py（另跑 run_tests.py 确认 29/29）。

## 总头检视备注

- 2026-12-20 14:30 总头拆阶段1卡：GUI 点击流端到端验收（P0-4）+ 回归 29 项。

## 收尾（照做）

1. `python pm/pm.py claim UI-06C --agent <你的名字>`
2. 写 `pm/progress/UI-06C.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-06C`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
