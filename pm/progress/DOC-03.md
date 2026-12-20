# DOC-03 · 文档同步（pc_client/README + shims/README）

- 状态：文档已同步，自检通过，待总头 accept。

## 做了什么

- 重写 `pc_client/README.md` 到当前形态（快照 2026-12-20 08:50）：
  - 状态总览补 CORE-05 网络层、CORE-06/06H 启动链（32 全局 + 完整 loadRole）、CORE-07 回放；
    UI-01/02/04；INT-02（20 项）与 INT-02H（review，补 biwu/challenge/activity → 23 项）。
  - 新增模块探针表 MOD-01..10（各探针路径/断言要点：biwu 29、activity 27+11 辅助、challenge 26、
    homeland 26 等），UI 探针 32/26/24。
  - 命令区补 `run_tests.py` 全量 23 项 / `--list` / `--only`，说明私服残留清理、临时项清理、
    fixture 还原、preserve_state 状态快照还原（biwu_state 等）。
  - 文件地图补 core/net.py、core/boot.py、core/replay.py、core/ui_bridge.py、ui/、fixtures/、
    tests/；补原版资产/网络/FZJH03/headless 全局坑要点。
  - 未决 shim 缺口改为 6 条 PENDING 表（mod_activity/mod_biwu/mod_challenge/mod_fight/
    mod_meridian/mod_task）+ 已 done 3 条 + mod_homeland 待登记；共性 LogSystem/AchievementSystem
    全局、PopText 静默层、Layer/PartUI/PartUI.lua、HttpManager.isNeedNewEncript。
  - 删除过时「待办（下一步）」CORE-03/05/06 表述与旧 780/92.2% 数字；换为剩余卡
    （UI-03 在途 → INT-01、INT-03、INT-04、UI-05）与 6 条 PENDING 合并。
- 更新 `pc_client/shims/README.md`：加载顺序表补 CORE-06 落地（00_env `EMPTY_FUNC`、10_cc `device`、
  60_bus `Game` 启动字段 + socket）；说明 boot 32 全局注入（不在 shim 层）；缺口区重写为
  6 条 PENDING + 已 done（mod_role/mod_skill/mod_map）+ mod_homeland 待登记全表，删除
  「3 条 PENDING」「当前两个请求」旧段落；状态节刷新到 2026-12-20。

## 怎么跑 / 验收

- `D:/software/python/python pc_client/core/loader.py` → RESULT: PASS（7/7 shim，14/14 全局，Lua 5.2；rc=0）。
- 过时表述检查：grep `3 条 PENDING|当前两个请求|待办（下一步）|20 项全量` 无命中。

## 未决 shim 缺口

- `pm.py shims` 6 条 PENDING：mod_activity / mod_biwu / mod_challenge / mod_fight / mod_meridian /
  mod_task（本卡只同步文档，不改公共 shim）；另 `pc_client/shims/requests/mod_homeland.lua`
  （MOD-07）尚未复制到 `pm/shim_requests/` 登记。
