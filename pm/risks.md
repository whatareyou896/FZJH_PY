# 风险登记（live）

> 每风险一行；状态：OPEN / WATCH / HIT（已发生） / CLOSED。由总头在周合并时更新。
> 依据：`reports/Python客户端重构-工作量估算与Agent分工.md` §5 + 2026-12-20 代码/进度检视（commit 8d8a517）。

| # | 风险 | 影响 | 对冲措施 | 责任 | 状态 |
|---|---|---|---|---|---|
| R1 | 模型 init 尾部拉 UI（`Role:init`；presenter 直调 Layer 单例；`Definition.lua:666` 把 `PopText` 覆盖成 UI 版） | 模块 agent 反复卡住、返工 | CORE-02 UI 静默开关 + 哑对象；缺口写 shim 请求。**检视**：09:15 已把 `PopText/RichPrint` 静默层并入 boot（Definition 加载后重设），4 条相关 shim done；剩余 `Layer/PartUI/PartUI.lua` 哑层（mod_biwu）未补 | core | WATCH |
| R2 | `MainCoroutinePool` / `while yield` 语义不对 | 所有 HTTP 回调挂死 | CORE-04 完成；`probes/bus` 67 项 + `run_tests.py` 20/20 全绿 | core | CLOSED |
| R3 | 会话密钥 FZJH03 / 签名 time-nonce-signature 对不上 | 全线解密失败 | `probes/net` 47 项 + `probes/boot` 13 项 + MOD-08 真实私服往返（HTTP 200 / errcode=0）全部通过 | core | CLOSED |
| R4 | 私服 688 端点中未覆盖部分 | 个别界面报错 | CORE-07 录制回放 + 接口降级桩。**检视：未落地统一降级桩**；MOD-08 用 `Net.request` 直连端点绕开 `BiWu` 方法链；MOD-09 被拒因缺真实端点往返；MOD-10/09 多处仅 grep 契约字符串 | core | OPEN |
| R5 | 存档字段漂移（`m_volume` `_flags` `nextRole`） | 导真实档失败 | CORE-01 真实存档 + boot 验证通过；`nextRole` 仅属性级持久化 + 契约核对，未走真实导档 | core | WATCH |
| R6 | 战斗随机数不可复现 | 无法对拍 | `setRandomSeed` 固定种子 + 轨迹哈希一致（`probes/fight` PASS，MOD-08 复用同样 seed=42 两轮一致） | MOD-06 | CLOSED |
| R7 | **PyInstaller 未安装** | 打包卡壳 | `pip install pyinstaller`（联网）或 embeddable Python；INT-03 仍 todo（等 M2）且 verify 为空 | INT-03 | CLOSED |
| R8 | UI 工作量被低估（交互态/提示/红点/动效） | M2/M3 拖期 | MVP 13 屏 + 文本/按钮级交互；UI-05 可选。**检视**：UI-03（8g）等 MOD-09 未开工；UI-05 30g；UI-04 已证 `doViewEvent` 需真实 uiNode 改走 snapshot | UI-* | CLOSED |
| R9 | 多 agent 并发写冲突 / 公共 shim 被踩 | 返工、合并堵车 | `claim` 重叠检测 + `submit` 越界扫描 + 只读指纹。**检视**：新增运行期共享状态面 —— 7900 私服、`jhserver/data/**` 状态 JSON、`pc_client/fixtures/*.json`（replay 重写）；MOD-08 探针会改写再恢复 `biwu_state.json`；MOD-07 改用专属端口 7917 规避 7900 争用；`run_tests.py` 已清理/还原，但探针并行仍有竞态 | 总头 | HIT |
| R10 | 没有版本控制，改坏了退不回 | 只能靠快照定位 | **已 git init + GitHub origin/main**（`8d8a517`，`.gitignore` 忽略 saves/logs/`jhserver/data/`） | 总头 | CLOSED |
| R11 | **回归套件盲区**：`run_tests.py`（20 项）未纳入新验收的 MOD-08 `biwu`、MOD-10 `challenge`，以及待返工的 MOD-09 `activity` | 新卡回退逃过 `gate --full` | 新开热修卡 **INT-02H**（owned `pc_client/run_tests.py`、`pc_client/tests/**`）补 3 项并复跑全量 | int-02 | CLOSED |
| R12 | **探针"通过"含金量不均**：MOD-09 用 grep 契约 + 手调私有 `__updateCurrency` 被拒；MOD-08 领奖断言「成功或幂等拒绝」恒真、战斗用本地角色非匹配对手；MOD-10 多处 grep 契约 + `ok1 or ok2` 弱断言 | "headless 通过"≠业务跑通；假绿 | MOD-09 返工后已通过真实购买/签到/元旦 2→5 往返；MOD-07 同样真实往返通过（R12 收窄）；UI-03/INT-01 任务卡继续要求真实操作断言，grep 仅辅助 | 各卡 | WATCH |
| R13 | **文档/看板漂移**：`pc_client/README.md` 停在 CORE-04 之后（仍把 CORE-06 列待办，无 run_tests/MOD-08/10）；`HANDOFF §2` 旧备注"3 条 PENDING"未随 6 条更新；`shims/README.md` 缺口区未含新 3 条 | 新 agent 误判现状 | DOC-03 已同步；**12:00 二次漂移** → 新开 **DOC-04**（0.3g）再同步并固化校验 | core | OPEN（2026-12-20 12:00 二次复发：README 写 23 项/6 PENDING/UI-03 claimed；已开 DOC-04；建议 gate 加文档数字校验 R25） |
| R14 | **公共缺口**：09:15 lead 合并 `LogSystem`/`AchievementSystem` 全局 + `PopText/RichPrint/PopYuanBaoBuyItemLayer` 静默进 `boot.py`（4 条 shim done）；**剩余 3 条**：`mod_biwu`（PartUI 哑层/HttpManager 桩）、`mod_meridian`（Audio/XingZhenEffects、Record 写档链）、`mod_fight`（AnimRes 桩）已由 **CORE-08** 合并（10/10 done，0 PENDING） | 缺口已全部落地，无残留 | 已闭环（CORE-08）；新探针优先用 boot 已注入全局，不要手写 LogSystem/PopText/AchievementSystem 兜底 | core | CLOSED |
| R15 | **git 追踪范围失控**：已跟踪 15427 文件，其中 `apk_decrypted` 4307 + `apk_official_decrypted` 4292 + `jhserver/client_fz/client_ink` 6420，与 R10 原建议（只追踪 `pc_client/ pm/ reports/`）相反；`.git` 27MB；PAT 曾出现在命令行 | 仓库膨胀、只读区 diff 噪声、误提交只读产物 | 建议后续 `git rm -r --cached apk_* jhserver/client_*` 并补 `.gitignore`（工作区文件不动）；PAT 改 credential helper 并轮换 | 总头 | OPEN |
| R17 | **并行会话互杀**：总头/QA/agent 同时跑回归共享 7900/7917、临时目录 → 假失败或互清进程 | 假红/假绿、排查成本 | INT-02I 已加 `.fzjh_suite.lock`（存活锁/外部占用 → rc=2 不抢占，过期锁自清）、端口释放校验、boot/replay `no_role_baseline` 隔离；e2e 启动前 refetch 清残留 | 总头/int-02 | WATCH |
| R18 | **`core/boot.py:download_role()` 未二次解密** `download_user_file_2` 的 `data`（JHHU02/FZJH03 密文串 `465a4a483033...`）→ `json.loads` 抛 JSONDecodeError | 真实私服下载存档链路不可用（当前 boot 探针走本地档掩盖） | INT-01 e2e 已用正确二次解密验证 21 项；**CORE-06I 已完成**（boot.download_role 对 `465a4a483033` 头先 net.decrypt 再 json.loads，明文/list 兼容；boot 13 项 + e2e 21 项 PASS） | core | CLOSED |
| R19 | **运行期残留膨胀**：e2e/私服产生 `jhserver/backups/role_reset_*`（每次建号/充值一份）、`jhserver/saves/`，并改写受跟踪的 `jhserver/account_archive_state.json` | 工作区脏、仓库噪声 | `.gitignore` 增补 backups/saves；验收后 `git checkout` 还原受跟踪状态文件；e2e 后续可把 backups 纳入快照清理 | 总头/INT-01 | OPEN |
| R20 | **回归套件仍缺 2 项**：`assets_extract`（INT-04）与 `e2e`（INT-01）不在 run_tests（25 项）| 两项验收面在 gate 之外 | **INT-02J 已完成**：25→27 项（+e2e +assets_extract），全量 27/27 PASS；状态还原升级为整树（89 文件+37 目录），assets 快照保护| int-02 | CLOSED |
| R21 | **探针复制劣化（R16 实测）**：`class LocalServer` 7 份、`def chk(` 17 文件、`except Exception/裸 except` 109 处、硬编码默认路径 4 处（bootstrap.lua:19、00_env.lua:114、fight/run.py:43、fight_demo.py:52）| 可维护性差、换机即挂 | **INT-05 已完成**：`probes/_common.py` 为 LocalServer/chk 唯一实现（6 探针迁移），4 处硬编码默认路径去除，换 cwd 跑 loader PASS；残余：core/e2e.py 仍自带一份 LocalServer（非本卡 owned） | int-05 | CLOSED |
| R22 | **assets_extract 幂等实现脆弱**：每次先 `os.remove` 清空 4 个分类目录再重生成，触发 bulk-delete 守卫致 accept 重验失败一次 | 验收假失败 | **INT-04H 已完成**：`.tmp_build` 暂存 → 10 项断言通过后 `os.replace` 原子提交；陈旧文件按旧 index 差集精确删除（提交报告 0 陈旧）；连跑 sha1 一致 | int-04 | CLOSED |
| R23 | **UI-03 探针遗留（QA P2）**：4 处 `mkdtemp(fz_ui03_*)` 泄漏；`_b_boot` 自设 PopText lambda/捕获与 boot 静默层重复；B3 `hangup_finished` 弱断言 + `_on_tick()`×60 私有快进；B4 `_store/_storeBag/_bagRole/__initCurrencyList` 私有构造 | 假绿残留、Temp 残留 | **UI-03H 已完成**：4 处 mkdtemp→TemporaryDirectory（2 轮 0 残留）；删自设 PopText/__POP 改断言 boot 注入静默；B3 改 QSignalSpy+真等 3s；B4 改 `Store:create()+setStore()+initStore` 公开链（仅替换网络函数喂数据并恢复）；--panels B 46→52 项 PASS，默认/A 不回归 | ui-03 | CLOSED |
| R24 | **剩余 3 条公共 shim PENDING**（mod_biwu / mod_meridian / mod_fight）未合并，探针各自本地兜底（另 INT-01 联调 `get_ckitems_list` 撞 `isNeedNewEncript` nil）| 行为分叉、重复踩坑 | **CORE-08 已完成**：10_cc preload PartUI 哑层+AnimResManager 桩、50_net json.encode 清洗、boot 注入 Audio/XingZhenEffects/DataBase luaTable/HttpManagerEx:addRecordCount/isNeedNewEncript；pm.py shims **0 PENDING** | core | CLOSED |
| R16 | **探针/测试重复代码**：INT-05 已收敛 `LocalServer` 到 `probes/_common.py`（6 探针迁移）并去掉 4 处硬编码默认路径；残余：`core/e2e.py` 仍自带 LocalServer、`except Exception` 仍约百处 | 可维护性 | 后续如触及 e2e 再复用 `_common`；新代码限定异常类型 | core/INT-01 | WATCH |
| R25 | **文档/看板漂移二次复发**：R13 关闭后 3 小时内 README/shims README 再次落后（回归项数、PENDING 数、UI-03 状态），且 risks.md 快照段未随动 | 新 agent 误判现状、返工 | 新开 **DOC-04**（0.3g）同步至 12:20 现状；建议 `gate --full` 增加只读文档数字校验（grep README 旧串即 FAIL）或每次 accept 强制 DOC 卡随行 | 总头 | CLOSED |
| R26 | **打包产物与源码版本漂移**：`pc_client/packaging/dist` 构建于 10:20，早于 INT-05（10:35）去除硬编码默认路径 → dist 内 `bootstrap.lua:19`/`shims/00_env.lua:114` 仍含旧 `E:/PythonProject` 路径（dist 被 gitignore，不污染仓库，直接分发仍换机即挂） | 分发包换机即挂 | `build_exe.py` 输出带源码 commit hash 标记；UI-05Z 收口时重跑 INT-03 重建 dist 并校验不含旧硬编码 | 总头/INT-03 | CLOSED |

| R27 | **阶段1 接入暴露的两点**：① 冻结 exe 下 `launcher` 拿 `sys.executable` 当 python 用，无法自起私服；② `lt_c_pvp` 按 `roles/legacy` 读写状态，经 `create_role` 产生 active role 后失败（38/39） | 双击 exe 仍需另起私服；非套件内直接跑 `lt_c_pvp` 假红 | 开卡 **UI-06E**（0.5g，frozen 模式 + FZJHServer.exe + lt_gui_frozen）与 **UI-05J**（0.2g，lt_c_pvp 适配 active role）；套件内（整树还原）不受影响 | 总头/UI-06 | CLOSED |

| R28 | **真实入口未挂载 51 面板**：`packaging/main.py` 仍是 UI-06A 的 13 面板硬编码表；51 面板/分组/长尾 wiring 只在探针与 e2e_gui 自建窗口生效 | 双击 exe 看不到 35 个长尾面板，wire_longtail 在真实 app 找不到面板 | 开卡 **UI-06F**（0.2g）：main.py 用 build_all_panels + PANEL_GROUPS 挂载 51 面板、更新 smoke、重打包验证、README 更新 | 总头/UI-06 | OPEN |

## 2026-12-20 检视扫描快照（证据）

- `python -m compileall` pc_client 全量语法 OK；PT 源码无 `TODO/FIXME/XXX/HACK` 遗留标记；无密钥硬编码（`github_pat/ghp_/password=` 0 命中）。
- `except Exception`/裸 except 100 处（集中在 probes 与清理逻辑，接受但新代码应限定异常类型）；`print()` 在 `pc_client/core` 仅 `__main__` 自检块。
- 规模：`pc_client/core` 10 文件 / `shims` 7+10 文件（7 公共 shim + 10 条 done 请求）/ `ui` 44 文件（panels 30，含 UI-05A–D 15 新面板）；最大 `10_cc.lua` 960 行、`replay.py` 782 行、`net.py` 573 行（可接受，继续观察 `replay.py` 膨胀）。
- 分发去向：R11→INT-02H/INT-02I/INT-02J（已补齐 27 项）；R12→MOD-09（返工已通过）/MOD-07（已通过）/UI-03H/INT-01/UI-05A–D（已检视）；R13→DOC-04（12:20 再同步）；R14→CORE-08（已合并，0 PENDING）；R15/R16→总头/INT-01；R19→总头收口/UI-05Z；运行期状态竞态（R9）→MOD-07/INT-02H/INT-02I/INT-02J。
