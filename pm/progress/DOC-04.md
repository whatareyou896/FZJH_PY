# DOC-04 · 文档同步：pc_client/README + shims/README + risks 快照（审计 1200 P1① 复发）

## 做了什么

- `pc_client/README.md`（同步到 2026-12-20 12:20，DOC-04 文档卡另计 0.3g）：
  - 顶部看板快照：**50 卡盘 / done 44 / review 0 / claimed 0 / 136.7 人日（91%）**，剩余 14.0g（UI-05E/F/G/H ready、UI-05Z 等 A–H、UI-05 母卡估时 0）。
  - 状态总览：CORE-00..07（含 06H/06I）、MOD-01..10、UI-01/02/03/03H/04、**UI-05A–D done（26/36/39/27 项）**、E–H ready + Z 等 A–H；**INT-02..02J 回归 27 项**（含 `e2e`/`assets_extract`/`ui_panels_b`）；INT-01/03/04/04H/05、CORE-08（0 PENDING 10/10 done）、DOC-01..03/04。
  - 自检与回归：27 项命令/顺序/`--list`/`--only` 示例；套件护栏（`.fzjh_suite.lock` rc=2、7900/7917 门禁、整树状态快照、`no_role_baseline`、fixtures/assets 保护、临时前缀含 `fz_ui03_`）；Explore 探针清单补齐 UI-03 `--panels B` 52 项、UI-04 24 条、UI-05 lt_a..d 与 `lt_c_pvp` 7900 端口说明。
  - 文件地图：新增 `core/e2e.py`、`probes/_common.py`、`shims/requests/`、`assets/`、`assets_extract/run.py`、`packaging/`、`ui/` 30 面板说明、`run_tests.py` 27 项；关键设计/踩坑补 10–12（`_common` harness、mixed 状态根级 `misc_extra_state` 快照、文档数字=看板 R13/R25）。
  - 未决 shim 缺口区改为 **0 条 PENDING（10/10 done）** 全量历史表 + CORE-08 合并落点；待办改为 UI-05E/F/G/H（审计硬要求）、UI-05Z 收口、DOC-04 等；删除旧串（20/23 项、6 条 PENDING、UI-03 claimed、INT-02I 待领取、待验收、24 项、UI-03 在途等）。
- `pc_client/shims/README.md`：快照刷新到 12-20 12:20；加载顺序表更新 `10_cc`（CORE-08 PartUI 哑层 + AnimResManager 桩）、`50_net`（`bind_json` mixed-key 清洗）、boot 公共注入（LogSystem/AchievementSystem/PopText 静默/Audio/XingZhenEffects/DataBase luaTable/HttpManagerEx:addRecordCount/isNeedNewEncript）；缺口区 0 PENDING 10/10 done 表全量状态对齐；运行期状态约定补根级 mixed 与整树还原；当前状态节刷新（UI-05A–D、27 项、剩余 E–H/Z、`doc` 同步）。
- `pm/risks.md`：不删风险行；R14 描述对齐 CORE-08（10/10 done、0 PENDING，状态 CLOSED）、R13 保持重开 OPEN、R19 OPEN；**新增 R25（文档/看板漂移二次复发，OPEN）与 R26（打包产物与源码版本漂移，WATCH）**；快照证据校对：`except Exception`/裸 except **100 处**、规模 `core 10 / shims 7+10 / ui 44（panels 30）`、最大 `10_cc.lua 960 行`，分发去向更新为 27 项/UI-05A–D/INT-02J/CORE-08/DOC-04。

## 怎么跑

- `D:/software/python/python pc_client/core/loader.py` → `RESULT: PASS`（14/14 全局，rc=0）
- `grep -nE "23 项|6 条 PENDING|UI-03 claimed|INT-02I 待领取|待验收|24 项" pc_client/README.md pc_client/shims/README.md` → 0 命中（rc=1）
- 数字与 `pm/board.json`（done 44 / 总 151g 含 DOC-04 0.3g / 剩余 14g）、`pm.py shims`（10 done / 0 PENDING）、`run_tests.py --list`（27 项）一致。

## 未决 shim 缺口

当前 `pm.py shims` **0 条 PENDING（10/10 done）**；本卡仅改 3 份文档，未改 shim/代码。
