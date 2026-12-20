# INT-02J · 回归套件补项：assets_extract + e2e（27 项）

- 状态：自检通过，待总头 accept。

## 做了什么（仅改 pc_client/run_tests.py、pc_client/tests/test_report.md）

- TESTS 25 → **27 项**：
  - `e2e`（INT-01，`pc_client/core/e2e.py`，`needs_server=True`、`preserve_state=True`，timeout 300）：
    套件**不预起私服**，`needs_server` 只复用端口门禁（项前等 7900 空闲、项后校验已释放）；
    e2e 自管 refetch + 三轮 Session 启停 7900，无双重启动冲突；跑前 ensure 端口空闲，跑后
    e2e finally 已 refetch 释放。
  - `assets_extract`（INT-04，`pc_client/assets_extract/run.py`，`preserve_assets=True`，timeout 300）。
- **共享状态保护升级为整树**：`snapshot_states/restore_states` 纳入 `STATE_NAMES` + `jhserver/*.json`
  + `STATE_TREE_ROOTS`（`data/`、`saves/`、`backups/`、`work/`），记录全部文件 bytes 与目录集合；
  还原时按字节写回改动文件、删除运行期新建文件/目录并清根级新建残留——e2e 建号产生的
  `active_role.json`、新 role 目录、saves、backups 等全部还原（实测写回 11 / 清理新建 12）。
- **资产保护**：`preserve_assets=True` 在 assets_extract 前快照 `pc_client/assets`（内容 + atime/mtime ns），
  跑后 `restore_files` 原样还原并 `_prune_empty_under` 清 `.tmp_build` 空目录——不脏改 assets、
  不依赖脚本自身幂等覆盖 mtime（对 INT-04H 原子 os.replace 兼容）。
- 保留既有互斥锁/独占端口门禁/no_role_baseline/fixtures 还原/临时项清理语义不回退；
  报告标题与套件说明更新为 27 项（INT-02/02H/02I/02J）。

## 怎么跑 / 验证

- 全量：`D:/software/python/python pc_client/run_tests.py` → **27/27 PASS，rc=0，229.85s**；
  `pc_client/tests/test_report.md` 27 行（e2e 19.51s / assets_extract 5.58s 均 PASS）。
- 子集 `--only e2e assets_extract` 2/2 PASS（29.19s）：跑前/跑后 jhserver 状态树 89 文件 +
  37 目录字节一致（new/gone/changed 均空）；assets 224 文件 hash+mtime_ns 完全一致；
  `.tmp_build` 无残留。跑后 7900/7917 closed、无锁、无临时项残留。

## 未决 shim 缺口

- `pm.py shims` 仍 3 条 PENDING：`mod_biwu` / `mod_meridian` / `mod_fight`（非本卡范围，等 CORE-08）。
