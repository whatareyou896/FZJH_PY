# INT-02J · 回归套件补项：纳入 assets_extract + e2e（27 项）

- 波次：W5　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- run_tests.py TESTS 25→27 项：+assets_extract（pc_client/assets_extract/run.py，无服务，保护 pc_client/assets 不脏改或依赖其幂等）、+e2e（pc_client/core/e2e.py，7900 自启/互斥，注意 e2e 自身会拉起/释放 7900 → 接入 needs_server 时避免双重启动或端口占用，建议参照 biwu 模式由套件管起停并让 e2e 复用已开 7900；preserve_state=True）
- pc_client/tests/test_report.md 更新为 27 项

## 验收

- run_tests.py 全量 27/27 PASS rc=0
- 锁/端口/状态还原语义不回退；跑完 7900/7917 释放、无临时项残留、jhserver 状态字节一致

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/run_tests.py 的 TESTS 中补两项：① assets_extract：pc_client/assets_extract/run.py（INT-04，无服务，10 项，产物在 pc_client/assets/，注意跑完不产生 git 脏改/或与 INT-04H 幂等兼容）；② e2e：pc_client/core/e2e.py（INT-01，21 项，真实私服 7900：注意 e2e 自身会 refetch+起停 7900，而套件 needs_server 项会预起私服 —— 接入前读 core/e2e.py main()：使其复用套件已启动的 7900（端口已开则不重复起，也不在结束时杀外部私服），preserve_state 保护 jhserver 状态；或让 run_tests 对 e2e 不进 needs_server 由 e2e 自管并确保串行无冲突。必须实测全量 27/27 PASS rc=0、更新 test_report.md、无残留进程/临时项/状态字节还原。只改 pc_client/run_tests.py 与 pc_client/tests/**。

## 总头检视备注

- 2026-12-20 10:15 总头依据 QA 审计 §1/§6 与 R11 残留盲区开卡：INT-02I 已补 homeland+ui_panels_b（25 项），但 assets_extract 与 e2e 仍未入回归。

## 收尾（照做）

1. `python pm/pm.py claim INT-02J --agent <你的名字>`
2. 写 `pm/progress/INT-02J.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-02J`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
