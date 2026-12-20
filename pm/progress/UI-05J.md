# UI-05J 进度卡（ui-05j）

## 做了什么
- 只改 `probes/ui/lt_c_pvp.py`（1 文件）：新增 active role 状态路径解析与快照适配。
  · `_resolve_role_state_dir()`：按私服 identity 同规则，读 `data/users/<acc>/active_role.json`
    的 roleId（或 account_archive_state.accounts.<*>.active/slots[].roleId）定位
    `roles/<rid>/state/`，无 active 回退 `roles/legacy/state`（兼容旧基线）。
  · `read_lunjian_count` 优先读 active 目标目录（服务端真实写入处），legacy 兜底；
    `prepare_biwu_state` 同时复位 active+legacy，保证可复跑。
  · `snapshot_states` 纳入 active_role.json（新建即清），`_state_dirs` 覆盖 active+legacy
    全目录；finally 还原，跑后 git 无改动。

## 怎么跑（自检全 PASS，rc=0）
- 基线两轮：`D:/software/python/python pc_client/probes/ui/lt_c_pvp.py` → RESULT: PASS（39/0）×2
- active role 场景两轮：先跑 `QT_QPA_PLATFORM=offscreen D:/software/python/python
  pc_client/packaging/main.py --smoke`（造 active role，10/10 PASS）→ 再跑 lt_c_pvp →
  RESULT: PASS（39/0）×2（关键断言「biwu_state.lunjian_records 计数 +1」在 active 目录通过）。
- 验后清理：smoke 造的 active role 目录/active_role.json/wallet 移入
  jhserver/backups/_trash_ui05j_*，account_archive_state.json 还原为 active=0 基线；
  git status jhserver 干净。

## 未决 shim 缺口
- 无（未改公共 shim；`pm.py shims` 保持 0 PENDING）。
- 根因确认：create_role 后服务端把 lunjian_records 写 active role 的 state 目录，
  旧探针恒读 legacy → 计数断言失败；非逻辑回归，UI-05C 本体不动。
