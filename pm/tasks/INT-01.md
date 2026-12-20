# INT-01 · 端到端联调（客户端 <-> 私服 7900）

- 波次：W5　估时：2 人日　可选：False
- 依赖：M1, UI-02, UI-03
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/core/e2e.py`
- `reports/pc_client_progress.md`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 登录->主界面->操作->upload_user_file_3 回传->重启再进；存档 zip 导入导出
- 联调问题清单

## 验收

- 连续两次重启进入后角色数据一致（金钱/背包/技能）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/core/e2e.py`

## 给这个 agent 的指令

联调 E:/PythonProject/fzjh_re/jhserver（私服 127.0.0.1:7900，启动：fz_boot_server.py --port 7900 --no-relay）与 pc_client：写 core/e2e.py 跑完整闭环 登录->主界面->改属性/买物品->upload_user_file_3->重启客户端->download_user_file_2->核对数据一致。把遇到的接口差异记入 reports/pc_client_progress.md。

## 总头检视备注

- 2026-12-20 08:25 总头检视（R12/R11/R16）：① 当前 verify 为空，派发前总头须先补自检命令（pc_client/core/e2e.py 冒烟 rc=0）；② 联调必须真实走私服 7900 全链路（启动/登录→任务→移动→挂机→商店→存档→比武），不得 grep/桩替代；③ 抽公共探针 harness（LocalServer/chk/pump）供复用；④ 依赖 UI-03 验收。
- 2026-12-20 09:28 总头：verify 已配置为 pc_client/core/e2e.py（需产出该脚本，退出码 0 冒烟/联调）；派发前无需再改。

## 收尾（照做）

1. `python pm/pm.py claim INT-01 --agent <你的名字>`
2. 写 `pm/progress/INT-01.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-01`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
