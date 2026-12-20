# INT-02H · 回归套件补项：纳入 biwu/challenge/activity（热修）

- 波次：W5　估时：0.5 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/run_tests.py`
- `pc_client/tests/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- pc_client/run_tests.py TESTS 增加 biwu / challenge / activity 三项
- pc_client/tests/test_report.md 更新为 23 项

## 验收

- run_tests.py 全量 23/23 PASS rc=0
- biwu 项执行后 jhserver/data 下 biwu_state.json 恢复、无残留私服/临时项

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/run_tests.py 的 TESTS 中补入三项：MOD-08 biwu（pc_client/probes/biwu/run.py，needs_server=True，注意它会改写并还原 jhserver/data 下 biwu_state.json）、MOD-10 challenge（pc_client/probes/challenge/run.py）、MOD-09 activity（pc_client/probes/activity/run.py，专业端口 7900，needs_server=True，跑前后快照还原 wallet/items_state/action_festival_state/shop_store_state）。确认每项前后清残留私服/临时项、fixture 快照还原覆盖 replay；重跑全量 run_tests.py 必须全绿 rc=0 且 pc_client/tests/test_report.md 更新为 23 项。只改 pc_client/run_tests.py 与 pc_client/tests/**。

## 总头检视备注

- 2026-12-20 08:25 总头检视开卡（R11）：run_tests.py 20 项未覆盖新验收的 MOD-08/10 探针与待返工的 MOD-09。

## 收尾（照做）

1. `python pm/pm.py claim INT-02H --agent <你的名字>`
2. 写 `pm/progress/INT-02H.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-02H`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
