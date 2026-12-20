# fzjh_re 二期（Phase 2）· 三会话项目框架

> 位置：`E:/PythonProject/fzjh_re/pm2/`　　CLI：`python pm2/pm2.py`（Windows 可 `pm2.cmd`）
> 一期档案（只读，不要改）：`pm/`（58 卡 / 155.9 人日全部 done：core、shims、51 面板、打包、29/29 回归）、`pc_client/mud/`（可玩切片 demo v3）
> 本期三个会话：**DEV-A 世界与战斗** / **DEV-B 角色与界面** / **QA 验收（只验收、不开发）**；lead = 用户。

一句话：**两张开发卡并行，一个验收口收口；任务卡是唯一契约，接口写死在 CONTRACT，状态在 board.json 里。**

---

## 1. 角色与权责（三个会话）

| 会话 | 角色 | 只能写（owned_paths 之外禁改） | 能做什么 | 不能做什么 |
|---|---|---|---|---|
| **DEV-A** | 世界与战斗 | `mud/engine.py` `world_data.py` `dialogue.py` `quest.py` `fight.py` `fight_view.py` `save.py` `headless_fight.lua` `screens/world_screen.py` `tests/test_*.py` | claim / submit 自己的卡 | 不改 `app.py`、`main_window.py`、`widgets.py`、其他 `screens/*`；**不能 accept**；不能领 dev-b 的卡 |
| **DEV-B** | 角色与界面 | `mud/app.py` `main_window.py` `widgets.py` `screens/__init__.py`、`screens/{status,bag,skill,quest,save}_screen.py` `tests_ui/test_*.py` | claim / submit 自己的卡 | 不改 engine/数据层/fight；**不能 accept**；不能领 dev-a 的卡 |
| **QA** | 验收（独立会话） | `pm2/qa/**` `pm2/reports/**` `pm2/accept/**`（验收记录，非产品代码） | `verify` / `accept` / `reject` / `gate`；抽检、反例、写验收单 | **不写产品代码**（`pc_client/**` 零改动）；**不领开发卡**；不能替开发改 bug |
| lead（用户） | 拍板 | 全部 | 改 ROADMAP/CONTRACT、裁决、`--as lead` override | — |

> 开发会话**不验收自己的卡**，也不能 accept 任何卡；验收会话**不写产品代码**，只判 PASS / REJECT 并给依据。这是本期与一期（总头兼验收）最大的不同。

## 2. 状态机

```
   todo ──claim(dev,须 assignee 匹配)──▶ claimed ──submit(verify rc=0+进度卡+不越界)──▶ review
     ▲                                      ▲                                           │
     │                                      └──────────── reject(qa,须 --note) ──────────┤
     └────────────────（依赖它的卡变 ready，仅 done 才解锁）◀── accept(qa,重跑 verify) ◀─ done
```

- `reject` 只把卡退回 `claimed`（交回原 owner）；`review_notes` 里留下 QA 的「哪条不过 / 怎么复现 / 期望 vs 实际」。
- 任何状态可 `block`（带 reason）；`unblock` 恢复。`--force` 只留给 lead。
- 同一张卡不能重复 claim；**同一个 owned_paths 被在途卡占用时，其他卡 claim 会被拒绝**（防止两个会话同时改一个文件）。

## 3. 四条硬规则（全部机器可查）

1. **任务卡是唯一契约**：`pm2/board.json`（机器读）+ `pm2/tasks/<ID>.md`（人读）。开始前读 `tasks/<ID>.md` 和 `CONTRACT.md` 对应段。
2. **所有权写进路径**：`owned_paths` 是该卡能改的全部路径。`claim` 查冲突；`submit` 拿 claim 快照做越界扫描（多改/少改都列出来）；只读区有指纹（`apk_official_decrypted/**`、`apk_decrypted/**`、`jhserver/**`、`reports/**`、`tupian/**`、`pm/**`）。
3. **验收即命令**：每张卡一条 `verify`（退出码 0 才算过）。`submit` 跑一遍，`accept` 会**重跑**；`gate` 再跑全量。QA 另按 `acceptance` 逐条核验 + 抽反例 + 体验抽检（手动/脚本）。
4. **接口冻结在 `pm2/CONTRACT.md`**：A/B 接缝按契约写；谁要改接口 → 写 `pm2/decisions/NNN-<topic>.md`（背景/提案/影响方/兼容结论）→ QA 验收时检查 → lead 确认。**不许私改对方目录**；发现对方缺接口 → 写 `pm2/requests/REQ-<from>-<to>-<NN>.md`。

## 4. 一轮怎么做（Round）

**开发（A/B 各自）**
1. `python pm2/pm2.py ready --as dev-a`　→ 看可领的卡
2. `python pm2/pm2.py show A-01`　→ 读 `pm2/tasks/A-01.md`（含所有权/交付/验收/verify）
3. `python pm2/pm2.py claim A-01 --as dev-a`
4. 实现 + 自测（在 `owned_paths` 内；新文件也算在 glob 里）
5. 写进度卡 `pm2/progress/A-01.md`（做了什么 / 怎么跑 / 未决问题）
6. `python pm2/pm2.py submit A-01 --as dev-a`（自动跑 verify + 越界扫描；不过就改）
7. 等 QA：`review` → `done`（过了）或 `claimed`（被打回，看 `review_notes` 修完再 `submit`）

**QA（验收会话）**
1. `python pm2/pm2.py status` / `roster`　→ 看 `review` 队列
2. `python pm2/pm2.py show <ID>` + `verify <ID>`　→ 读卡、跑命令
3. 逐条对照 `acceptance` 核验（+ 反例/边界，必要时自己写探针到 `pm2/qa/`）；写 `pm2/reports/<ID>.md`（结论/证据/问题）
4. 过 → `python pm2/pm2.py accept <ID> --as qa --note "..."`
   不过 → `python pm2/pm2.py reject <ID> --as qa --note "AC2 不过：命令/期望/实际"`
5. 阶段末/里程碑 → `python pm2/pm2.py gate --as qa [--full]`；写 `pm2/reports/M1-gate.md`

**lead（用户）**：看 `python pm2/pm2.py roster` / `report`；只改路线与契约、拍板；不打代码。

## 5. DoR / DoD

- **DoR（可领）**：`todo` + 依赖全部 `done` + 无 block + 不与在途卡路径重叠（`ready` 自动判定）
- **DoD（可 submit）**：进度卡 ≥20 字 + `verify` rc=0 + 无越界 + 未碰只读区
- **可 accept**：QA 逐条 `acceptance` 通过 + 重跑 verify 通过 + 手/脚本体验抽检通过 + 无越界改动
- **里程碑 gate**：全部 review 卡 verify PASS + 只读区未动 + 回归 `gates.fast`（mud 三项 smoke）PASS；`--full` 再加 `pc_client/run_tests.py` 29 项

## 6. 命令速查

```
python pm2/pm2.py status                       # 总览（按状态/负责人/阶段）
python pm2/pm2.py roster                       # 三个会话各自进度
python pm2/pm2.py ready --as dev-a             # 可领的卡
python pm2/pm2.py show A-01                    # 看任务卡（tasks/A-01.md）
python pm2/pm2.py claim A-01 --as dev-a        # 领卡
python pm2/pm2.py submit A-01 --as dev-a       # 提交（跑 verify + 越界扫描）
python pm2/pm2.py verify A-01                  # 只跑 verify
python pm2/pm2.py accept A-01 --as qa --note "…"
python pm2/pm2.py reject A-01 --as qa --note "…"
python pm2/pm2.py block A-01 --reason "…" / unblock A-01
python pm2/pm2.py gate --as qa [--full]        # 里程碑闸门
python pm2/pm2.py report                       # 写 pm2/reports/status-<ts>.md 并打印
```

## 7. 目录布局

```
fzjh_re/
├─ pm2/                          ← 二期框架（只读：README/ROADMAP/CONTRACT/board/tasks/…）
│  ├─ README.md                  本文件：角色/规则/流程/命令
│  ├─ ROADMAP.md                 ★ 进度设计：M1–M4、M1 卡表、阶段 S1–S4、gate 出口
│  ├─ CONTRACT.md                ★ 接口契约 v1（Screen 协议 / Engine API / 存档 / 战斗窗口）
│  ├─ board.json                 ★ 唯一状态源（17 张 M1 卡：state/owner/assignee/verify/owned…）
│  ├─ tasks/<ID>.md              任务卡（agent 读这份）
│  ├─ prompts/{dev-a,dev-b,qa}.md  三个会话的开场白（可直接贴）
│  ├─ templates/progress.md      进度卡模板
│  ├─ pm2.py / pm2.cmd           唯一 CLI
│  ├─ ownership.json             所有权与只读区配置
│  ├─ readonly_baseline.json     只读区指纹基线（pm2.py init）
│  ├─ claims/<ID>.json           claim 凭证 + 文件快照（越界归因用）
│  ├─ progress/<ID>.md           进度卡（dev 写）
│  ├─ reports/<ID>.md、M1-gate.md  QA 验收单/里程碑报告
│  ├─ accept/<ID>.md             QA 接受记录
│  ├─ qa/                        QA 验收脚本（e2e_m1.py 等）
│  ├─ requests/                  REQ 接口/跨域请求
│  ├─ decisions/NNN-*.md         ADR（接口/路线变更）
│  └─ logs/                      verify 输出留档
└─ pc_client/                    产品代码（受 owned_paths 约束）＋ 只读素材/原版数据
```

## 8. 红线（违反即验收打回）

- 开发只改自己 `owned_paths`；发现要动别人文件 → 发 REQ 或申请新卡，**别"顺手改"**
- QA 不改产品代码（`pc_client/**` 一字节都不改；只写 `pm2/qa`、`pm2/reports`、`pm2/accept`）
- 不改只读区（原版解密数据、旧 reports、tupian、pm/ 一期档案）
- 不留未归因改动（`submit` 前 `git status` 自查；无关的临时文件不要丢进 `pc_client/`）
- `verify` 必须是**可复跑、退出码 0/非 0** 的命令（shell 脚本 or python 脚本都行；输出放 `pm2/logs/`）
