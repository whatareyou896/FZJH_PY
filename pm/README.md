# fzjh · Python 客户端重构 · 项目管理框架（第一版）

> 位置：`E:/PythonProject/fzjh_re/pm/`　　CLI：`pm/pm.py`（Windows 双击用 `pm.cmd`）
> 一句话：**任务卡是唯一契约，所有权写进文件，验收是一条命令，状态在 `board.json` 里而不是在谁的记忆里。**

---

## 1. 为什么是这个形状（3 个真实痛点）

| 痛点 | 多 agent 异步时的后果 | 框架里的对策 |
|---|---|---|
| 937 行级共享文件（`bootstrap.lua`、`lua_host.py`、`shims/*`）被多个人同时改 | 互相覆盖、越改越坏，没人知道是谁改坏的 | **单写者 + 路径所有权**：`claim` 时检测重叠并拒绝；`submit` 时扫越界（§4） |
| "做完了"没有客观标准 | 总头要逐个翻代码，无法规模化验收 | **验收即命令**：每张卡带一条 `verify`，退出码 0 才算完成；`accept` 时重跑（§5） |
| agent 之间没有共享记忆 | 缺口没人知道、重复劳动、状态丢失 | **三条文件通道**：任务卡下行、进度卡上行、shim 请求横向；日报自动汇总（§6） |

**设计约束**：纯标准库、离线可跑、不依赖 git（本机不是仓库）、agent 只需会跑 5 条命令。**耗时 0 配置**：
每个 agent 读 `pm/tasks/<ID>.md` → `pm.py claim` → 干活 → 写进度卡 → `pm.py submit`。

---

## 2. 角色

| 角色 | 谁 | 权限 | 只管什么 |
|---|---|---|---|
| **总头（lead）** | 用户 / 主会话 | 一切；`accept` / `reject` / `gate` / `block` | 派活、验收、合并 shim 请求、更新风险与 ADR |
| **core agent**（主干） | 1 个（可串行 1 人） | 写 `pc_client/core/**`、`pc_client/shims/*.lua`（公共层）、`lua_host.py`、`bootstrap.lua` | CORE-00…07；合并 `shim_requests/*`；维护公共 shim |
| **模块 agent** | 5 个并发（MOD-01…10 轮转） | 只写 `pc_client/probes/<mod>/**` + `pc_client/shims/requests/mod_<mod>.lua` | 让某一玩法在 headless 下跑通并交断言 |
| **UI agent** | 1–2 个并发 | 只写 `pc_client/ui/**`（UI-01 后） | PyQt5 面板 + 战斗演出 |
| **integrator**（可选，可由总头兼） | — | `pc_client/{tests,e2e,packaging,assets_extract}/**` | INT-01…04：联调、回归、打包、资源 |

> 一个"人"可以同时持有多张**不重叠**的卡；同一目录永远只有一个在途写者。

---

## 3. 目录布局

```
fzjh_re/
├─ pm/                          ← 框架本体（改这个目录不进越界扫描）
│  ├─ README.md                 本文档
│  ├─ pm.py                     唯一 CLI（status/ready/show/claim/submit/accept/reject/verify/block/gate/daily/shims/init）
│  ├─ pm.cmd                    Windows 包装（ASCII + CRLF）
│  ├─ board.json                ★ 唯一状态源：27 张卡 + 状态/owner/verify/依赖/所有权
│  ├─ ownership.json            所有权规则：scope_roots、ignore、只读区（deep/glob 两档）
│  ├─ readonly_baseline.json    只读区指纹基线（pm.py init 生成）
│  ├─ tasks/<ID>.md             任务卡（agent 读这一份；人可读版）
│  ├─ progress/<ID>.md          ★ 进度卡（agent 写完才允许 submit）
│  ├─ shim_requests/*.lua       ★ 模块 → core 的缺口请求（core 合并后 pm.py shim-done）
│  ├─ claims/<ID>.json          领取凭证 + 当时 pc_client 的文件指纹快照（用于越界归因）
│  ├─ logs/<ID>_<ts>.log        verify 输出日志（每次 submit/accept/gate 落一份）
│  ├─ daily/YYYY-MM-DD.md       每日自动日报
│  ├─ decisions/000N-*.md       ADR 决策记录（为什么这么定）
│  ├─ risks.md                  风险登记（live，R1–R10）
│  └─ templates/                进度卡 / shim 请求 / ADR / agent 开场白 模板
├─ pc_client/                   ← 交付代码（受 scope/所有权约束）
├─ reports/                     估算、逆向报告（只读）
├─ apk_official_decrypted/      只读 + 指纹监控
└─ jhserver/                    只读 + 指纹监控（只盯 *.py / fz_api/*.py，运行期 saves/ 不算）
```

---

## 4. 状态机与所有权

```
                 claim(--agent)            submit (verify+越界+进度卡)        accept (总头)
   ┌──────┐ ───────────────▶ ┌─────────┐ ─────────────────────▶ ┌────────┐ ───────────▶ ┌──────┐
   │ todo │                  │ claimed │                        │ review │              │ done │
   └──────┘ ◀─────────────── └─────────┘ ◀───────────────────── └────────┘              └──────┘
      ▲                          │               reject(--note)        │
      │                          └──── block/unblock（任意状态，带 reason）┘
      └──（只有 accept 后，依赖它的卡才会变 ready）
```

**所有权模型（三条规则，全部机器可查）**

1. **任务卡上的 `owned_paths` 是该任务能改的全部路径**（glob：`*` 不跨目录，`**` 跨目录）。
   core 的卡写 `pc_client/core/**`、`pc_client/shims/*.lua`；模块卡写 `pc_client/probes/<mod>/**`、`pc_client/shims/requests/mod_<mod>.lua`；UI 卡写 `pc_client/ui/patches/<screen>.py` 等。
   `pc_client/shims/*.lua` 只匹配 `shims/` 顶层，**不会**匹配 `shims/requests/*`，所以 core 与模块的写域天然不交。
2. **`claim` 冲突检测**：与任何在途（claimed/review）任务的所有权 glob **有交集就拒绝**（`--force` 可越权，但会留痕）。
3. **`submit` 越界扫描**：拿 `claim` 时的快照和当前 `pc_client` 逐文件比对，**每个变化文件都必须能归因到某个在途任务的 `owned_paths`**；
   归因不了 → 判为越界失败。只读区（APK 解密产物、私服源码）另有**指纹**（文件数/总字节/最大 mtime 的 sha1），一变就红。
   > 代价：这是启发式归因（并发越多，"别人的改动"越会出现在你的报告里，但会单列为 `others` 信息，不扣你的分）。`--force` 是唯一后门。

---

## 5. 质量门禁

**DoR（准出：一张卡能被领取的前提）** — `pm.py ready` 自动判定
- [ ] 依赖卡全部 `done`（`M0..M4` 里程碑标记忽略）
- [ ] 无在途任务与它所有权重叠
- [ ] 无 block

**DoD（准入：一张卡能被 `accept` 的条件）** — `pm.py submit` 自动判定
- [ ] `pm/progress/<ID>.md` 存在且 ≥20 字（做了什么 / 怎么跑 / 未决 shim 缺口）
- [ ] 自检命令 `verify` 退出码 0（脚本不存在直接判 FAIL，提示"先产出"）
- [ ] 未越界（§4 规则 3），未碰只读区
- [ ] `accept` 时会**重跑** verify（防提交后又改坏）

**里程碑闸门** — `python pm/pm.py gate [--full]`
- 重跑所有 `review` 卡的自检；只读区指纹核对；`--full` 再跑 `pc_client/run_tests.py` 全量回归。任何 FAIL → 退出码 1，不许宣布里程碑。

---

## 6. 三条信息通道 + 两个台账

| 通道 | 方向 | 载体 | 谁写 | 谁读 | 何时 |
|---|---|---|---|---|---|
| **任务卡** | 总头 → agent | `pm/tasks/<ID>.md` | 总头（board 生成） | agent | 派活时 |
| **进度卡** | agent → 总头 | `pm/progress/<ID>.md` | agent | 总头 | submit 前（缺了不许提交） |
| **shim 请求** | 模块 → core | `pc_client/shims/requests/mod_<mod>.lua` | 模块 agent | core agent | 发现公共 shim 缺口的任何时候 |
| ADR | 所有人 | `pm/decisions/000N-*.md` | 总头/提出者 | 所有人 | 做了不可逆的选择时 |
| 风险登记 | 总头 | `pm/risks.md` | 总头 | 所有人 | 每周合并 |

**shim 请求的闭环**：模块写请求 → 排序（`pm.py shims` 看 PENDING）→ core 合并进 `shims/*.lua` → `pm.py shim-done mod_<mod>` 标 `.done` → 模块下次跑探针回归即可删自己的临时绕过。**不合并也能活**：模块可在自己 `probes/<mod>/` 里带临时 shim，不阻塞。

---

## 7. CLI 速查

所有命令在 `E:/PythonProject/fzjh_re` 下跑（或 `pm\pm.cmd <子命令>`）：

| 命令 | 作用 | 什么时候用 |
|---|---|---|
| `python pm/pm.py status` | 总览表：27 卡状态/owner/人日/ready/blocked + 只读区异常 | 每天第一眼 / 随时 |
| `python pm/pm.py ready` | 现在就能派出去的卡 | 派活前 |
| `python pm/pm.py show MOD-06` | 一张卡的完整内容 | 派活 / 答疑 |
| `python pm/pm.py claim MOD-06 --agent mod-fight` | 领卡：todo→claimed，记 owner，拍快照，查冲突 | **agent 第一步** |
| `python pm/pm.py submit MOD-06` | 交卡：跑 verify + 越界扫描 + 进度卡检查 → review | **agent 最后一步** |
| `python pm/pm.py verify MOD-06` | 只跑自检命令（不交卡） | 调试 |
| `python pm/pm.py accept MOD-06` / `reject MOD-06 --note "..."` | 总头验收 / 打回 | 每天收口 |
| `python pm/pm.py block MOD-06 --reason "缺 xxx"` / `unblock MOD-06` | 标阻塞 / 解阻塞 | 卡住时 |
| `python pm/pm.py gate --full` | 里程碑闸门 | M1/M2 宣布前 |
| `python pm/pm.py daily` | 生成 `pm/daily/<今天>.md`：完成/在途/待验收/阻塞/可派发/待合并 shim | 每天收工时 |
| `python pm/pm.py shims` / `shim-done mod_role` | 待合并 shim 请求 / 标记已合并 | core 每周合并 |
| `python pm/pm.py init [--force]` | 建立/重建只读区指纹基线 | 首次（已做）/ 只读区确实要更新时 |

---

## 8. 运行节奏

| 频率 | 动作 | 负责人 | 产物 |
|---|---|---|---|
| **波次（Wn）开始** | `pm.py ready` → 给每张卡套 `templates/agent_brief.md` 派发；agent 自领 `claim` | 总头 | 一组 claimed 卡 |
| **每日收工** | `pm.py daily`；把 review 卡逐张 `accept`/`reject`；`block` 的卡当天给结论 | 总头 | `pm/daily/<date>.md` |
| **每周合并** | `pm.py shims` 全量合并；`pm.py gate`；更新 `risks.md`；必要时写 ADR | core + 总头 | done 卡 + 风险更新 |
| **里程碑（M1/M2）** | `pm.py gate --full` 全绿才宣布；再 `ready` 下一波 | 总头 | 里程碑记录 |

**派活五步（给 agent 的口令，可直接贴）**：
`claim <ID>` → 读 `tasks/<ID>.md` → 干活 → 写 `progress/<ID>.md` → `submit <ID>`。见 `pm/templates/agent_brief.md`。
**总头五步**：`status` → `ready` → 派 → `accept/reject` → `daily`。

---

## 9. 现在已就绪 + 立即可以做的事

- [x] `board.json`：27 张卡（来自 `reports/agent_tasks.json`），状态全 `todo`，含 `verify` 命令
- [x] `tasks/*.md` 27 份任务卡、4 个模板、risks.md（R1–R10）、ADR-0001、`pm.cmd`
- [x] 只读区指纹基线（`pm.py init` 已建立）
- [x] CLI 全命令可用（见 §10 冒烟记录）

**第一次派活就是这两条命令**：
```
python pm/pm.py claim CORE-00 --agent core
python pm/pm.py ready            # 会列出 CORE-01..04 + MOD-01/02（CORE-00 done 后 MOD-01/02 才变 ready）
```
> CORE-00 未 accept 前，CORE-01..04 不会变 `ready`（它们依赖 CORE-00 且与它所有权重叠），这是框架**故意**的：先把 `bootstrap` 拆完、所有权契约定死，再放并行。

---

## 10. 以后要换工具怎么办（不重设计）

`board.json` 每张卡的字段和 issue 一一对应：`id`→编号，`title`→标题，`state`→列（todo/claimed/review/done），`owner`→assignee，
`depends_on`→blocked-by，`acceptance`+`verify`→验收标准。将来若 `git init`（`apk_decrypted/` `saves/` 进 `.gitignore`），
`pm.py` 的 `scope_report` 可从"快照 diff"换成 `git diff --name-only HEAD`，其余命令与流程不变（见 risks.md R10 / ADR-0001）。
