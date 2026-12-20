# INT-02H · 回归套件补项（biwu / challenge / activity）

- 状态：自检通过，待总头 accept。

## 做了什么

- `pc_client/run_tests.py` TESTS 由 20 项 → **23 项**，在 `map` 之后补入：
  - `biwu`（MOD-08，`probes/biwu/run.py`，`needs_server=True`，`preserve_state=True`）
  - `challenge`（MOD-10，`probes/challenge/run.py`，`preserve_state=True`）
  - `activity`（MOD-09，`probes/activity/run.py`，`needs_server=True`，`preserve_state=True`）
- 新增共享状态保护：`preserve_state` 项执行前按字节快照 `jhserver/data/users/**` 的
  wallet / items_state / action_festival_state / shop_store_state / biwu_state（含 jhserver
  根级 legacy 候选），执行后按字节还原并清理运行期新建残留（探针超时/异常也能兜底，
  `biwu_state.json` 跑后必恢复原样）。
- 私服清理沿用既有逻辑：`needs_server` 项前后调用 `cleanup_stale_server`（只杀命令行含
  `fz_boot_server` 的 7900 监听进程）；`SERVER_PROBES` 补记 biwu/activity。
- `test_report.md` 由套件重新生成：标题改为「INT-02 / INT-02H」，标注全量 23 项。

## 怎么跑

- 全量：`D:/software/python/python pc_client/run_tests.py`（rc=0）
- 只跑新增三项：`D:/software/python/python pc_client/run_tests.py --only biwu challenge activity`

## 验证结果

- 全量 **23/23 PASS，rc=0，总耗时 212.48s**；报告 `pc_client/tests/test_report.md` 23 行。
- 子集三项先试跑 3/3 PASS（31.3s）：biwu 12.4s / challenge 5.5s / activity 11.6s。
- 跑后核对：biwu_state.json 等 26 个状态文件前后哈希零变化；7900 端口关闭；无根级
  shop_store_state.json 残留；无临时项残留；fixtures 已还原。

## 未决 shim 缺口

- 无新增；既有 6 条 PENDING（`mod_activity` / `mod_biwu` / `mod_challenge` / `mod_fight` /
  `mod_meridian` / `mod_task`）不在本卡范围。改动仅 `pc_client/run_tests.py`、
  `pc_client/tests/test_report.md`。
