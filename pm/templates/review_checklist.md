# 验收 / 派发 / 收口 · 复用清单（2026-12-20 固化，来自 MOD-07/08/09/10/INT-02 验收轮）

> 用法：总头或 QA 每次收卡前扫 §1；审模块探针扫 §2；写风险/派活扫 §3–§4；环境坑直接抄 §5。
> 所有命令在 `E:/PythonProject/fzjh_re` 下跑，解释器只用 `D:/software/python/python`（默认 python 缺依赖）。

## 1. 收卡验收清单（review → accept / reject）— 逐项过

- [ ] `pm.py status` 看 state/owner/依赖；`pm.py show <ID>` 看 notes 与 verify。
- [ ] `pm/progress/<ID>.md` 存在且 ≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口；**别只看它自述**。
- [ ] `pm/logs/<ID>_*.log` 最新一份：确认是 submit 时的输出，记录项数（OK/FAIL）。
- [ ] **独立重跑** `pm.py verify <ID>`（或直接跑任务卡 verify 命令）：rc=0 且输出与进度卡声称一致。
- [ ] 亲自跑 accept（会重跑 verify）；FAIL 不 `--force`，先查原因。
- [ ] 验收标准逐条对照（任务卡「## 验收」）：不是"有断言"就算，要是**验收点名的那个行为**。
- [ ] 产物在 `owned_paths` 内：`git status --short` 查越界（scope 外的 `tools/`、`pm/` 也要看；本轮清理过 `tools/verify_mod09_rerun.py`）。
- [ ] 只读区未动：`pm.py gate` 输出「只读区未动」。
- [ ] 通过的卡记入 `HANDOFF §2` 一行（命令+项数+关键数值）；不通过的 `pm.py reject <ID> --note "可执行的具体补测要求"`。
- [ ] reject 备注三要素：**缺什么断言 / 怎么补（起什么服务、调什么端点、断言什么数值）/ 补完怎么自检**。

## 2. 反「假绿」清单（审模块探针 / 新卡 verify）— 命中任一即打回

| # | 假绿模式 | 识别（grep 或读代码） | 反例（本轮的） |
|---|---|---|---|
| G1 | grep 源码当断言 | 读 `jhserver/fz_api/*.py` 数 `'xxx' in text`、`type(m.f)=="function"` | MOD-09 首版签到/月卡：纯契约 grep → reject |
| G2 | 恒真断言 | `got_ok or already` 这类「成功或失败都算过」 | MOD-08 领奖断言：任何 HTTP 200 都通过 |
| G3 | 手调私有方法冒充业务 | 探针里直接写 `__updateCurrency(-100)`、`_currencyList =`、`obj._xxx =` | MOD-09 首版「购买」：绕过 buyGoods/校验 |
| G4 | 弱存在断言 | `ok1 or ok2`、只查 `~= nil`、`pcall` 返回 ok 不验值 | MOD-10 科举/图鉴 `ok1 or ok2` |
| G5 | 用错输入 | 战斗/流程没用验收要求的对象（本地角色替代匹配对手） | MOD-08 战斗用 `User:getRole()` 而非 fight2/4 对手档 |
| G6 | 绕过真实网关 | 不走 `Net.request`/50_net 签名加密，直接拼请求或纯本地赋值 | MOD-08 用 `Net.request` 是对的；手调端点参数算半程 |
| G7 | 状态不还原 / 残留 | 改 `jhserver/data/**` 无 `finally` 还原；跑完有残留 `fz_boot_server`、临时目录 | MOD-07/09 已做到快照+finally 还原 |
| G8 | 守卫形同虚设 | socket patch 无正面测试；无 connect 目标汇总 | MOD-08 正面测守卫对官方 IP 抛错 + 连接目标汇总仅 127.0.0.1 |
| G9 | 不可复现 | 没固定种子/没 SetTime；连跑两轮数值不同 | MOD-03/06/07/09 均两轮一致 |
| G10 | 硬编码 / 拷贝糊弄 | 写死 `E:/PythonProject/fzjh_re`；拷 `LocalServer`/`chk` 到新文件；自造端口不隔离 | MOD-07 用专属 7917 端口、路径用 `PC_CLIENT/ROOT` 推导 |

**合格探针最低配置**：`BootRuntime`/`MainLoop(tick)` 装配 + 私服端点往返（HTTP 200 + errcode==0 + 可观测变化：钱包/背包/状态字段）+ `finally` 还原状态 + 本机白名单 socket 守卫 + 两轮可复现 + grep 断言降级为 `[辅助]` 不计失败。

## 3. 风险登记对账（`pm/risks.md`）

- [ ] 逐条过 R 表：证据是否仍成立？状态是否该动（OPEN / WATCH / CLOSED）？
- [ ] 已关闭的写证据（哪个探针/哪条命令/哪个 commit）；不再 OPEN 挂着。
- [ ] 新问题用同一行格式追加 R17+：**现象 → 影响 → 对冲措施 → 责任 → 状态**，并在文末留证据快照。
- [ ] 每条风险要有去处：新卡（如 INT-02H/DOC-03）、某张卡的硬要求、或总头/后续收口事项；无去处的风险不算登记。

## 4. 派发 / 开卡清单

- [ ] `pm.py ready` 确认可领（依赖 done、无所有权重叠、无 block）；新卡写进 `pm/board.json`（字段照旧卡：id/wave/title/estimate_days/optional/depends_on/owned_paths/deliverables/acceptance/prompt/verify/state/owner/blocked/notes），同步写 `pm/tasks/<ID>.md`。
- [ ] 新卡的 `owned_paths` 不得与在途卡重叠；`verify` 不能为空（INT-01/INT-03 目前为空 → 派发前必补）。
- [ ] 每张卡在 `notes` 与任务卡「## 总头检视备注」写 2–4 条硬要求（来自风险分发）。
- [ ] 派发口令用 `pm/templates/agent_brief.md` 模板，替换 `<ID>` / `<agent 名>`；每会话不同 `--agent`。
- [ ] 验收命令必须是**一条、可复跑、退出码 0**；带服务依赖的探针说明端口与启停（7900 复用/拉起，7917 专属）。

## 5. 环境 / 命令速查（本轮实测）

```bash
# 看板/验收/闸门
D:/software/python/python pm/pm.py status | ready | show <ID> | verify <ID>
D:/software/python/python pm/pm.py accept <ID>            # 重跑 verify 通过才 done
D:/software/python/python pm/pm.py reject <ID> --note "..."
D:/software/python/python pm/pm.py gate --full            # review 重验 + 只读指纹 + run_tests.py
D:/software/python/python pm/pm.py daily | shims | shim-done <name>

# 回归/语法/卫生
D:/software/python/python pc_client/run_tests.py           # 全量（INT-02H 后 23 项，~3-5 min）
D:/software/python/python -m compileall -q pc_client
git status --short && git log --oneline -5
```

- **推送**：本机 schannel 吊销检查会失败 → 用 `GIT_SSL_NO_VERIFY=1 git -c http.sslBackend=openssl push ...`；fine-grained PAT 用 GitHub 用户名 `whatareyou896:<token>`（`x-access-token` 会被拒）。
- **端口**：默认私服 `127.0.0.1:7900`（探针已开则复用，未开自拉 `--no-relay --no-snapshot` 跑完关）；MOD-07 用专属 `7917` 避免并行争用；并行探针冲突时先查残留 `fz_boot_server`。
- **git 卫生**：`.gitignore` 已含 `pc_client/saves/`、`pc_client/logs/`、`jhserver/boot_log.txt` 等与 `jhserver/data/`；跑完探针确认工作区只多该多文件。
- **记忆**：每轮收口向 `E:/PythonProject/.workbuddy/memory/YYYY-MM-DD.md` 追加 1 行（accept/reject 清单 + 看板数字 + commit）。

## 6. 本轮新增坑速查

- 打回不要只说“不够”，要写**端点名 + 断言数值 + 还原要求**（MOD-09 返工一次通过即因备注可执行）。
- 探针用自己的专属端口（7917）可行，但验收标准不能写死 7900；HANDOFF/任务卡写清端口约定。
- 模块 agent 可能把辅助脚本写到 `tools/`（scope 外，submit 扫不到）→ 收卡时 `git status` 必看，越界产物删除并提醒。
- 探针改写 `jhserver/data/**` 状态文件必须 `snapshot → finally restore`，否则复跑与共享账号被污染（`wallet.json` / `items_state.json` / `action_festival_state.json` / `shop_store_state.json` / `biwu_state.json`）。
- `run_tests.py` 不会自动发现新探针（TESTS 是显式列表）→ 每验收一个带 verify 的新模块卡，就顺手核查它是否已在 `TESTS`（盲区即热修卡，如 INT-02H）。
- 文档漂移是常态：`pc_client/README.md` 会停在旧版本 → 每次验收后要么同步、要么开 DOC 卡，不留“过时待办”。
