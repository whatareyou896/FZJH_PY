# DOC-04 · 文档同步：pc_client/README + shims/README + risks 快照（审计 1200 复发）

- 波次：W6+　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/README.md`
- `pc_client/shims/README.md`
- `pm/risks.md`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/README.md 同步到当前：50 卡盘/44 done/136.7 人日(91%)、回归 27 项（INT-02J：含 e2e/assets_extract/ui_panels_b）、pm.py shims 0 PENDING（10/10 done）、UI-05 拆卡 A–H+Z（A–D done、E–H ready、Z 等）、ready 只有 E/F/G/H；删除旧串「23 项」「6 条 PENDING」「UI-03 claimed」「INT-02I 待领取」「mod_homeland 待登记」
- pc_client/shims/README.md 缺口区刷新为 0 PENDING（全部 10 条 done + 历史记录），状态节同步到 12-20 12:20
- pm/risks.md 快照证据校对：与 board 实际数字一致（except 100 处 / R14/R24 已 CLOSED / R13 重开 OPEN / R25、R26 新增 / R19 OPEN）

## 验收

- pc_client/core/loader.py PASS（7/7 shim、14/14 全局）
- grep 检查旧串 0 命中：在 pc_client/README.md 与 pc_client/shims/README.md 中 grep -nE "23 项|6 条 PENDING|UI-03 claimed|INT-02I 待领取|待验收|24 项" 无命中
- 文档中的数字与 pm/board.json 一致（44 done / 27 项回归 / 0 PENDING / ready=E,F,G,H）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/core/loader.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re 按 QA 审计 2026-12-20_1200.md P1①（R13/R25 文档漂移复发）同步三份文档到 12:20 现状：① pc_client/README.md——状态总览：50 卡盘 / done 44 / 136.7 人日(91%) / review0 / claimed0 / ready=UI-05E,F,G,H / UI-05Z 等 A–H；回归 run_tests.py 27 项（含 e2e、assets_extract、ui_panels_b；INT-02J）；shims 0 PENDING（10/10 done）；UI-05 拆为 A–H+Z（A–D done 26/36/39/27 项，E–H ready）；删掉过时「20/23 项」「6 条 PENDING」「UI-03 claimed」「INT-02I 待领取」；② pc_client/shims/README.md——缺口区改为 0 PENDING（mod_biwu/mod_meridian/mod_fight 已由 CORE-08 合并，全 10 条 done），状态节刷新到 12-20 12:20；③ pm/risks.md——只校对本文档内数字与快照（总头已同时写入 R13 重开/R25/R26 等内容，保持一致，不要删风险行）。自检 D:/software/python/python pc_client/core/loader.py PASS + 旧串 grep 0 命中。只改这三个 md。

## 总头检视备注

- 2026-12-20 12:20 总头依据 QA 审计 2026-12-20_1200 P1① 开卡（R13 重开 / R25）：README 仍写 23 项/6 条 PENDING/UI-03 claimed，与现状 27 项/0 PENDING/44 done 严重脱节。

## 收尾（照做）

1. `python pm/pm.py claim DOC-04 --agent <你的名字>`
2. 写 `pm/progress/DOC-04.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit DOC-04`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
