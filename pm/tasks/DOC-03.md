# DOC-03 · 文档同步：pc_client/README + shims/README（CORE-05..MOD-10/INT-02）

- 波次：W5　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/README.md`
- `pc_client/shims/README.md`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/README.md 同步到 CORE-05/06/06H/07、MOD-03..10、UI-02/04、INT-02 run_tests.py、6 条 PENDING shim 缺口
- pc_client/shims/README.md 缺口区补 mod_activity/mod_biwu/mod_challenge/mod_fight/mod_meridian/mod_task

## 验收

- pc_client/core/loader.py 自检 PASS（7/7 shim，14/14 全局）
- README 无过时待办（不再把 CORE-05/06 列为未做、不再写「3 条 PENDING」）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/core/loader.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 同步 pc_client/README.md 与 pc_client/shims/README.md 到当前状态：CORE-05/06/06H/07、MOD-03/04/05/06/08/10、UI-02/04、INT-02（run_tests.py 20 项）、6 条 PENDING shim 缺口（LogSystem/AchievementSystem 全局、PopText 静默层、Layer/PartUI/PartUI.lua、HttpManager.isNeedNewEncript）与已 done 的 mod_role/mod_skill/mod_map；删掉过时的 CORE-06 待办与「3 条 PENDING」旧表述。自检命令 D:/software/python/python pc_client/core/loader.py 需 PASS。只改这两个 md。

## 总头检视备注

- 2026-12-20 08:25 总头检视开卡（R13）：pc_client/README 停在 CORE-04 之后，shims/README 缺口区未含新 3 条。

## 收尾（照做）

1. `python pm/pm.py claim DOC-03 --agent <你的名字>`
2. 写 `pm/progress/DOC-03.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit DOC-03`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
