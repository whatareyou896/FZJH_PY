# INT-02I · 回归套件补项（homeland + ui --panels B）

- 状态：自检通过，待总头 accept。

## 做了什么

- `run_tests.py` TESTS 23 → **25 项**：
  - `homeland`（MOD-07，`probes/homeland/run.py`，`needs_server=True`、`server_port=7917`、
    `preserve_state=True`），插在 `activity` 之后；
  - `ui_panels_b`（UI-03，`probes/ui/run.py --panels B`，46 项 offscreen），插在 `ui_panels_a` 之后。
- 端口校验：起私服项（7900/7917）退出后 `_wait_port_free` 确认端口释放，未释放判 **FAIL**
  并清理残留 fz_boot_server；`cleanup_stale_server` 泛化为任意端口。
- 状态保护扩展：`STATE_NAMES` 增补 homeland 5 个状态文件（land/home/person/state/homeland.json）。
- R17 最小修复：`.fzjh_suite.lock`（JSON pid/started/argv），存活锁 → **rc=2** 不抢占，过期锁自动清理；
  起跑时 7900/7917 被外部占用 → rc=2（不抢杀外部私服；仅过期锁遗留才清残留）；每项起私服前
  端口被外部插入则等 10s、仍占用中止 rc=2；`fz_ui03_` 加入 `TEMP_PREFIXES`。
- boot/replay 账号基线隔离：INT-01 e2e 遗留 `active_role.json` + `account_archive_state.json`
  槽位，使 `download_user_file_2` 下发角色档 → boot（`core/boot.py` 未二次解密 data）与
  replay（seeded=False）失败。已把该运行期状态还原到 HEAD 基线；并给两项加 `no_role_baseline`：
  运行期临时还原「active=0 + 无 active_role.json」，跑后按字节原样还原（含删除新建 active_role）。

## 怎么跑 / 验证

- 验收：`D:/software/python/python pc_client/run_tests.py` → **25/25 PASS，rc=0，191.95s**；
  `pc_client/tests/test_report.md` 25 行（标题 INT-02/INT-02H/INT-02I，含互斥锁记录）。
- 专项：子集 `--only homeland ui` 5/5 PASS（39.46s，含 ui 默认/panels A/panels B/fight_demo 不回归）；
  锁/忙端口单测：存活锁 rc=2、7917 被占用 rc=2 不杀外部监听、过期锁自动清理；
  污染账号下 `--only boot replay` 2/2 PASS 且 archive/active_role 字节还原一致。
- 跑后核对：7900/7917 关闭、无 `.fzjh_suite.lock`、无 `fz_ui03_*`/临时项、无根级状态残留、
  `account_archive_state.json` == HEAD；改动仅 `pc_client/run_tests.py`、`pc_client/tests/test_report.md`。

## 未决 shim 缺口

- `pm.py shims` 3 条 PENDING：`mod_biwu` / `mod_meridian` / `mod_fight`（本卡不改公共 shim）。
- 备注：`jhserver/backups/role_reset_*`、`jhserver/saves/`、`pc_client/core/e2e.py` 等为 INT-01 产物，未动。
