# 回归测试报告（INT-02 / INT-02H / INT-02I / INT-02J）

- 时间: 2026-12-20 17:03:53
- 解释器: `D:\software\python\python.exe`（Python 3.12.7）
- 工作目录: `E:/PythonProject/fzjh_re`
- 命令: `D:\software\python\python.exe pc_client/run_tests.py`
- 套件: 全量 29 项（本次执行 29 项；INT-02H 补 biwu/challenge/activity，INT-02I 补 homeland/ui_panels_b，INT-02J 补 e2e/assets_extract，UI-06C 补 e2e_gui）
- 互斥锁: 已获取套件互斥锁 .fzjh_suite.lock（pid=44116）
- 判定: 每项退出码为 0 且输出无 `RESULT: FAIL` 行才算 PASS
- 结果: **PASS** — 通过 29 / 失败 0，总耗时 325.00s
- 环境清理: storage 清理临时项 1 个；replay 还原 pc_client/fixtures（写回 6 / 删除 0）；task 清理临时项 1 个；biwu 还原 jhserver 状态文件（写回 1 / 清理新建 0）；activity 还原 jhserver 状态文件（写回 1 / 清理新建 0）；homeland 还原 jhserver 状态文件（写回 1 / 清理新建 5）；e2e 还原 jhserver 状态文件（写回 2 / 清理新建 2）；e2e_gui 还原 jhserver 状态文件（写回 1 / 清理新建 1）；assets_extract 还原 pc_client/assets（写回 224 / 删除 0）

## 汇总

| # | 名称 | 说明 | 结果 | 耗时 | 命令 |
|---|---|---|---|---|---|
| 1 | `storage` | CORE-01 存档持久化 / DataBase 真实化 | PASS | 8.29s | `D:\software\python\python.exe pc_client/probes/storage/run.py` |
| 2 | `cc` | CORE-02 cc.* 无头核心桩 + 调度器 | PASS | 23.15s | `D:\software\python\python.exe pc_client/probes/cc/run.py` |
| 3 | `bus` | CORE-04 事件/协程底座（MainCoroutinePool/MessageCenter） | PASS | 25.81s | `D:\software\python\python.exe pc_client/probes/bus/run.py` |
| 4 | `net` | CORE-05 网络传输 + 加解密 + 签名 + 握手（自启私服） | PASS | 5.32s | `D:\software\python\python.exe pc_client/probes/net/run.py` |
| 5 | `third` | CORE-03 third.* 库 shim | PASS | 0.85s | `D:\software\python\python.exe pc_client/probes/third/run.py` |
| 6 | `role` | MOD-01 角色 / 装备 / 背包 / 物品 | PASS | 4.23s | `D:\software\python\python.exe pc_client/probes/role/run.py` |
| 7 | `skill` | MOD-02 武学 / 技能 | PASS | 2.04s | `D:\software\python\python.exe pc_client/probes/skill/run.py` |
| 8 | `boot` | CORE-06 启动/登录链（本地档 + 私服网络闸门） | PASS | 26.42s | `D:\software\python\python.exe pc_client/probes/boot/run.py` |
| 9 | `fight` | MOD-06 战斗系统（固定种子无头战斗） | PASS | 6.89s | `D:\software\python\python.exe pc_client/probes/fight/run.py` |
| 10 | `replay` | CORE-07 录制 / 回放 / 日志 / 未定义全局守卫 | PASS | 21.35s | `D:\software\python\python.exe pc_client/probes/replay/run.py` |
| 11 | `meridian` | MOD-03 经脉 / 神兵 / 拳脚 / 自创武学 / 领悟 | PASS | 2.05s | `D:\software\python\python.exe pc_client/probes/meridian/run.py` |
| 12 | `task` | MOD-04 任务系统（主线 / 师门 / 师门建设 / 日常） | PASS | 5.26s | `D:\software\python\python.exe pc_client/probes/task/run.py` |
| 13 | `map` | MOD-05 地图 / 行动 / 移动 / 挂机 | PASS | 4.94s | `D:\software\python\python.exe pc_client/probes/map/run.py` |
| 14 | `biwu` | MOD-08 比武 / PVP 匹配 / 战报 / 领奖（自启私服） | PASS | 10.25s | `D:\software\python\python.exe pc_client/probes/biwu/run.py` |
| 15 | `challenge` | MOD-10 挑战地图 / 梦境 / 传承 / 师门 / 杂项 | PASS | 5.19s | `D:\software\python\python.exe pc_client/probes/challenge/run.py` |
| 16 | `activity` | MOD-09 活动 / 商城 / 钱包 / 邮件（真实购买/签到/元旦，自启私服） | PASS | 9.43s | `D:\software\python\python.exe pc_client/probes/activity/run.py` |
| 17 | `homeland` | MOD-07 家园 / 买地 / 摆家具 / 派仆人（专属端口 7917 自启私服） | PASS | 12.56s | `D:\software\python\python.exe pc_client/probes/homeland/run.py` |
| 18 | `e2e` | INT-01 端到端联调（真实私服全链路 + 连续两次重启一致；e2e 自管 7900 起停） | PASS | 19.79s | `D:\software\python\python.exe pc_client/core/e2e.py` |
| 19 | `e2e_gui` | UI-06C GUI 点击流端到端（offscreen 面板信号→原版模型 + 重启存档一致；自管 7900） | PASS | 13.70s | `D:\software\python\python.exe pc_client/core/e2e_gui.py` |
| 20 | `assets_extract` | INT-04 资源解包（只读 APK → pc_client/assets，原子幂等） | PASS | 5.79s | `D:\software\python\python.exe pc_client/assets_extract/run.py` |
| 21 | `ui` | UI-01 PyQt5 UI 框架 / 通用控件 / Lua 桥（默认无参 offscreen） | PASS | 3.71s | `D:\software\python\python.exe pc_client/probes/ui/run.py` |
| 22 | `ui_panels_a` | UI-02 核心界面组 A（--panels A） | PASS | 3.28s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels A` |
| 23 | `ui_panels_b` | UI-03 核心界面组 B（--panels B，46 项） | PASS | 10.95s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels B` |
| 24 | `ui_panels_all` | UI-05Z 聚合收口（--panels all：UI-01/A/B + lt_a..h 共 11 组 370 项） | PASS | 69.87s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels all` |
| 25 | `ui_fight_demo` | UI-04 战斗演出（offscreen 事件驱动） | PASS | 11.01s | `D:\software\python\python.exe pc_client/probes/ui/fight_demo.py` |
| 26 | `core_loader` | CORE-00 shim 装配 + 全局检查 | PASS | 0.87s | `D:\software\python\python.exe pc_client/core/loader.py` |
| 27 | `lua_host` | lua_host 公式/属性宿主冒烟 | PASS | 1.50s | `D:\software\python\python.exe pc_client/lua_host.py` |
| 28 | `role_host` | role_host 属性链 9 项对拍 | PASS | 2.02s | `D:\software\python\python.exe pc_client/role_host.py` |
| 29 | `core_loop` | CORE-04 主循环冒烟（MainLoop） | PASS | 0.84s | `D:\software\python\python.exe pc_client/core/loop.py` |

## 详情

### 1. storage —— PASS

- 说明: CORE-01 存档持久化 / DataBase 真实化
- 命令: `D:\software\python\python.exe pc_client/probes/storage/run.py`
- 结果: PASS（rc=0）
- 耗时: 8.29s（开始 17:03:53）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 读档属性 lv        = 50
  [OK] 读档属性 exp       = 15748
  [OK] import_zip 识别 PC 备份包
  [OK] import_zip 解析出 RoleData
  [OK] import 后读回与原始数据相等
  [OK] import 后属性一致 (atk=580.491948)
  [OK] import_zip 识别账号 v2 包
  [OK] v2 包解析 userid=23456/lv=12
VERIFY PASS（0 项失败）
  [OK] 子进程验证 rc=0
== CORE-01 自检汇总 ==
RESULT: PASS
~~~

### 2. cc —— PASS

- 说明: CORE-02 cc.* 无头核心桩 + 调度器
- 命令: `D:\software\python\python.exe pc_client/probes/cc/run.py`
- 结果: PASS（rc=0）
- 耗时: 23.15s（开始 17:04:02）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] cc.exports == _G
--- 4. 常量 / 数学 / Director ---
  [OK] 常量/数学 20 项断言全过
  [OK] Director 场景/窗口/事件/纹理缓存常用调用不抛错
  [OK] replaceScene 后 getRunningScene 为 scene
  [OK] getAnimationInterval 反映 setter
--- 5. 抽样 require（每模块独立运行时） ---
  抽样 30 个 app.models.* → 通过 30/30
  [OK] 抽样 30 个 models require ≥28 通过
== CORE-02 自检汇总 ==
通过 41 项，失败 0 项
RESULT: PASS
~~~

### 3. bus —— PASS

- 说明: CORE-04 事件/协程底座（MainCoroutinePool/MessageCenter）
- 命令: `D:\software\python\python.exe pc_client/probes/bus/run.py`
- 结果: PASS（rc=0）
- 耗时: 25.81s（开始 17:04:25）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] loadstring("return 1+1")() == 2
  [OK] TableProxy 已接管 table.getn / table.insert / pairs（原版行为）
  [OK] 全局 MessageCenter / MainCoroutinePool / BlockCoroutinPool / CoroutineStack 就位
  [OK] Game:setLogicLoop / setRenderLoop 钩子被 _PC_BUS.step 调用
  [OK] 阻塞协程占用帧时逻辑循环被跳过（4 帧占用→hits=0，第 5 帧恢复→1）
  [OK] stats 字段完整（frame/clock/block_frames/logic_frames/errors）
--- 8. Helper 并入后的 models require 覆盖率 ---
  抽样 30 个 app.models.* → 通过 30/30（20.4s）
  [OK] 抽样 30 个 models require ≥29 通过
== CORE-04 自检汇总 ==
通过 67 项，失败 0 项
RESULT: PASS
~~~

### 4. net —— PASS

- 说明: CORE-05 网络传输 + 加解密 + 签名 + 握手（自启私服）
- 命令: `D:\software\python\python.exe pc_client/probes/net/run.py`
- 结果: PASS（rc=0）
- 耗时: 5.32s（开始 17:04:51）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 网络执行在后台线程池（线程名 pc-http-*，非主线程 MainThread）
  [OK] 完成后无在途/待取结果（inflight=0, pending=0）
--- 6. 原版 third.http.Request 经 cc.XMLHttpRequest 跑通 ---
  [OK] third.http.Request:create() → setMethod/setUrl/setResponseCallback/send 经 XHR 完成
--- 7. 无桥降级与调度器无残留 ---
  [OK] 无 _PC_NET 时下一帧以 status=0 失败回调（不挂死）
  [OK] 裸运行时无残留 pump 调度
  [OK] 主运行时 _PC_CC.pending()==0（pump 空闲自动摘除）
  [OK] MainLoop 无错误记录
== CORE-05 自检汇总 ==
通过 47 项，失败 0 项
RESULT: PASS
~~~

### 5. third —— PASS

- 说明: CORE-03 third.* 库 shim
- 命令: `D:\software\python\python.exe pc_client/probes/third/run.py`
- 结果: PASS（rc=0）
- 耗时: 0.85s（开始 17:04:56）
- 尾部关键输出（最后 6 行）:

~~~text
json 对拍: 20/20
rx 直通=2 tick派发=True values=[7, 8, 42]
cocos class + iskindof       PASS
third.inherit                PASS
third.NewClass               PASS
RESULT: PASS
~~~

### 6. role —— PASS

- 说明: MOD-01 角色 / 装备 / 背包 / 物品
- 命令: `D:\software\python\python.exe pc_client/probes/role/run.py`
- 结果: PASS（rc=0）
- 耗时: 4.23s（开始 17:04:57）
- 尾部关键输出（最后 12 行）:

~~~text
穿剑 -> atk 实际改变（非恒等桩）                           PASS
卸剑 -> 回到 quanjiao 且 atk 还原                     PASS
物品#1 新增非折叠剑 x1                                 PASS
物品#2 再加一把 -> 2 个不同实例                           PASS
物品#3 新增可折叠 x5                                  PASS
物品#4 再叠 x3 -> 单格 count=8                       PASS
物品#5 取走 x3 -> 余 5                              PASS
物品#6 按 onlyId 删除指定剑                            PASS
物品#7 取走最后一把 -> 0                               PASS
物品#8 超背包容量被拒                                   PASS
物品增删断言: 8 例
RESULT: PASS
~~~

### 7. skill —— PASS

- 说明: MOD-02 武学 / 技能
- 命令: `D:\software\python\python.exe pc_client/probes/skill/run.py`
- 结果: PASS（rc=0）
- 耗时: 2.04s（开始 17:05:02）
- 尾部关键输出（最后 12 行）:

~~~text
--- 4. 突破 SkillBreakThrough 材料扣减（1 例） ---
  [OK] 突破前默认阶段 breId=100001 / Blevel=1000 / 道具=5
  [OK] 突破成功回调 ok=true 且请求参数正确（id=100002/skill=haotianzhang）
  [OK] 突破后 breId=100002 / Blevel=1010
  [OK] 突破材料扣减 reitem_list（xiandan 5→3）
  [OK] currencyVersion 写回（=7）
--- 5. 自创武学入口 SkillHelper id 互转 ---
  [OK] selfCreatedSkillDataIdToSkillId 拼接（10001_selfCreatedSkill_7）
  [OK] skillIdToSelfCreatedSkillDataId 反解（=7）
  [OK] checkIsSelfCreatedSkillId 判自创 id（真/普通假）
汇总: 18 项通过
RESULT: PASS
~~~

### 8. boot —— PASS

- 说明: CORE-06 启动/登录链（本地档 + 私服网络闸门）
- 命令: `D:\software\python\python.exe pc_client/probes/boot/run.py`
- 结果: PASS（rc=0）
- 耗时: 26.42s（开始 17:05:04）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 启动闸门 get_token
  [OK] 启动闸门 get_time
  [OK] 启动闸门 getWebConfig
  [OK] 启动闸门 get_partition_list2
  [OK] download_user_file_2 无档→errcode=1（正确触发建号）
--- 4. 连续跑 3 次无随机崩溃（本地启动链） ---
  第 1 次: atk=533.741948 lv=50 OK
  第 2 次: atk=533.741948 lv=50 OK
  第 3 次: atk=533.741948 lv=50 OK
  [OK] 3 次全通过（无随机崩溃）
汇总: 13 项通过
RESULT: PASS
~~~

### 9. fight —— PASS

- 说明: MOD-06 战斗系统（固定种子无头战斗）
- 命令: `D:\software\python\python.exe pc_client/probes/fight/run.py`
- 结果: PASS（rc=0）
- 耗时: 6.89s（开始 17:05:31）
- 尾部关键输出（最后 12 行）:

~~~text
    第1场：frames=1851 result=LOSE events=4526 hash=1851|1=800.0,800.0;2=800...
    第2场：frames=1851 result=LOSE events=4526 hash=1851|1=800.0,800.0;2=800...
    第3场：frames=1851 result=LOSE events=4526 hash=1851|1=800.0,800.0;2=800...
  [PASS] 3 场帧数一致
  [PASS] 3 场结果一致
  [PASS] 3 场逐帧 qi 轨迹哈希一致
[4] 不同种子 → 轨迹不同（随机性 sanity）
  [PASS] seed=123 轨迹 ≠ seed=42 轨迹
[5] PvE 结算写回 Role
    战斗前 qi=800.0 → 战斗后 qi=0.0（玩家角色战斗末 qi=0.0）
  [PASS] 写回后 role.qi == 玩家战斗末 qi
RESULT: PASS
~~~

### 10. replay —— PASS

- 说明: CORE-07 录制 / 回放 / 日志 / 未定义全局守卫
- 命令: `D:\software\python\python.exe pc_client/probes/replay/run.py`
- 结果: PASS（rc=0）
- 耗时: 21.35s（开始 17:05:38）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 首次读取带 traceback 定位
  [OK] 汇总字典 / 文本报告包含该符号
  [OK] 汇总落盘 pc_client/logs/undefined_globals.log
--- 4. LogSystem / MainLogSystem 落文件 ---
  [OK] LogSystem:log 写入 pc_client/logs/logsystem.log
  [OK] MainLogSystem:log 写入同一文件
  [OK] ReplayLogger 记录内存缓冲
--- 5. 录制/回放阶段日志 ---
  [OK] replay.log 存在且含 record 与 replay 记录
  [OK] replay.log 含 chain 完成记录
汇总: 25 项通过, 0 项失败
RESULT: PASS
~~~

### 11. meridian —— PASS

- 说明: MOD-03 经脉 / 神兵 / 拳脚 / 自创武学 / 领悟
- 命令: `D:\software\python\python.exe pc_client/probes/meridian/run.py`
- 结果: PASS（rc=0）
- 耗时: 2.05s（开始 17:06:00）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 招式表 setter 链可用
  [OK] SkillCreator 模板 id 可设/可读
  [OK] 自创招式序列化入口存在
--- 5. 领悟（ActiveZhaoMeditate 配置表 + 私服契约） ---
  [OK] 境界表 1..9 存在
  [OK] 残页表非空（657 种）
  [OK] 残页含 toEnergyBase/toProficiencyBase/costTimeBase
  [OK] 领悟常量表可读（powerToProficiencyBase）
  [OK] 私服 6 个领悟端点契约齐备
  [OK] 客户端方法映射齐全（start/cancel/complete/fuse/advance）
  [OK] 私服客户端领悟系统源码存在（只读核对）
RESULT: PASS（34 项通过 / 0 项失败）
~~~

### 12. task —— PASS

- 说明: MOD-04 任务系统（主线 / 师门 / 师门建设 / 日常）
- 命令: `D:\software\python\python.exe pc_client/probes/task/run.py`
- 结果: PASS（rc=0）
- 耗时: 5.26s（开始 17:06:02）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 挂机任务列表（12 个，可点击 Work 任务 id=10001,10010）
  [OK] 点击任务 10001「池边打鱼」类型=0 currType=3(Work) 初始 status=0 dailyWork=0
  [OK] workForTask 调 recordClickTask(taskId=10001) → status=1(Cooldown) / dailyWork=1 / startTime=1797687600
  [OK] 点击奖励入货币：exp +200（期望 200）
  [OK] 存档数据写入 role.hangUpTasks.__tasks["10001"]（dCount=1 status=1 startTime=1797687600）
--- 5. 任务存档字段回写（User:saveRole → DataBase:getRoleData） ---
  [OK] saveRole 后 DataBase:getRoleData 可读回
  [OK] 回写 tasks.task16：state=5 dCount=1 zCount=1 currTaskId=nil
  [OK] 回写 teacherTask：ContributionPoint=971 dCount=1 receiveTask=0 isComplete=N
  [OK] 回写 hangUpTasks.__tasks["10001"]：dCount=1 status=1 startTime=1797687600
汇总: 34 项通过
RESULT: PASS
~~~

### 13. map —— PASS

- 说明: MOD-05 地图 / 行动 / 移动 / 挂机
- 命令: `D:\software\python\python.exe pc_client/probes/map/run.py`
- 结果: PASS（rc=0）
- 耗时: 4.94s（开始 17:06:07）
- 尾部关键输出（最后 12 行）:

~~~text
--- 3. 挂机 60s 产出（CalHangUpTaskRewards） ---
  [OK] 60s 产出 2 条奖励（pot/exp）
  [OK] 潜能产出 > 0
  [OK] 经验产出 > 0
  [OK] 60s < 120s 产出（时间线性）
  [OK] 雅士加成时间分段可执行
--- 4. MapRole 队伍/状态（BaseMap room roles） ---
  [OK] 玩家已加入房间角色列表
  [OK] checkRoleIsInRoom 命中
  [OK] getDefaultRoomId 可读
  [OK] 地图状态标签服务已挂载（非法 tagId 按原版报错）
RESULT: PASS（23 项通过 / 0 项失败）
~~~

### 14. biwu —— PASS

- 说明: MOD-08 比武 / PVP 匹配 / 战报 / 领奖（自启私服）
- 命令: `D:\software\python\python.exe pc_client/probes/biwu/run.py`
- 结果: PASS（rc=0）
- 耗时: 10.25s（开始 17:06:12）
- 尾部关键输出（最后 12 行）:

~~~text
  reward_list: errcode=1 errmsg=本周奖励已经领取过了
--- 7. ReplayBattle 回放桩 ---
  [OK] ReplayPVPBattleRunner require 成功
  [OK] 有 create / runReplayBattle 方法
  [OK] 同 seed 回放轨迹逐帧一致
--- 8. 全程仅 127.0.0.1:7900（守卫汇总） ---
  [OK] 守卫对官方 IP 主动抛错（有效性）
  [OK] 守卫拦截非本机连接 == 0（运行期）
  [OK] 所有连接目标均为本机
  [OK] 未连接官方 119.23.215.99:9529
  连接目标: ['127.0.0.1']（共 9 次 connect）
RESULT: PASS (29 OK, 0 FAIL)
~~~

### 15. challenge —— PASS

- 说明: MOD-10 挑战地图 / 梦境 / 传承 / 师门 / 杂项
- 命令: `D:\software\python\python.exe pc_client/probes/challenge/run.py`
- 结果: PASS（rc=0）
- 耗时: 5.19s（开始 17:06:23）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] TeacherBuildSystem:create 成功
  [OK] familyId = youxia
  [OK] gbpoint / reputation / taskNumDay 可查
  [OK] setGbpoint 写回
  [OK] 建设方法齐备（Donate/Promote/Effect 资源）
  [OK] 私服契约 teacher_build 端点齐备
--- 5. 杂项（科举/图鉴/挂机收益） ---
  [OK] 私服契约 challengemap_enter / finish 存在
  [OK] 私服契约轶闻值字段 anecdote 存在
  [OK] 挂机 60s 产出 2 条（pot/exp）
  [OK] 科举/图鉴模块可 require
RESULT: PASS（26 项通过 / 0 项失败）
~~~

### 16. activity —— PASS

- 说明: MOD-09 活动 / 商城 / 钱包 / 邮件（真实购买/签到/元旦，自启私服）
- 命令: `D:\software\python\python.exe pc_client/probes/activity/run.py`
- 结果: PASS（rc=0）
- 耗时: 9.43s（开始 17:06:28）
- 尾部关键输出（最后 12 行）:

~~~text
  [辅助] OK 活动 get_daily_task_reward 契约
  [辅助] OK 商城限购字段 limitBoughtCount/buyLimit 契约
  [辅助] OK wallet 单一真源 currencies 契约
  [辅助] OK items_currency 币种定义 yuanbao/money 契约
  [辅助] OK 客户端 BaiDuanGe 模型可 require + doReward 方法
--- 7. 全程仅 127.0.0.1:7900（守卫汇总） ---
  [OK] 守卫对官方 IP 主动抛错（有效性）
  [OK] 守卫拦截非本机连接 == 0（运行期）
  [OK] 所有连接目标均为本机
  [OK] 未连接官方 119.23.215.99:9529
  连接目标: ['127.0.0.1']（共 13 次 connect）
RESULT: PASS（27 项核心断言通过 / 0 失败；辅助 11 项）
~~~

### 17. homeland —— PASS

- 说明: MOD-07 家园 / 买地 / 摆家具 / 派仆人（专属端口 7917 自启私服）
- 命令: `D:\software\python\python.exe pc_client/probes/homeland/run.py`
- 结果: PASS（rc=0）
- 耗时: 12.56s（开始 17:06:39）
- 尾部关键输出（最后 12 行）:

~~~text
  派仆人：pr_1001 派工 stay_room_time=1700003600（回读一致）
--- 5. 门客/生活产出（模型接口 + 私服契约，辅助） ---
  [OK] 门客/生活/派遣模型可 require
  [OK] 生活产出 FurnitureModel:dinner 真实方法存在
  [辅助] 私服契约 homeland_land 买地端点齐备 — OK
  [辅助] 私服契约 homeland_furniture 摆家具端点齐备 — OK
  [辅助] 私服契约 homeland_person 派仆端点齐备 — OK
--- 6. 全程仅 127.0.0.1:7917（守卫汇总） ---
  [OK] 守卫对官方 IP 主动抛错（有效性）
  [OK] 守卫拦截非本机连接 == 0（运行期）
  [OK] 所有连接目标均为本机
RESULT: PASS（26 项通过 / 0 项失败）
~~~

### 18. e2e —— PASS

- 说明: INT-01 端到端联调（真实私服全链路 + 连续两次重启一致；e2e 自管 7900 起停）
- 命令: `D:\software\python\python.exe pc_client/core/e2e.py`
- 结果: PASS（rc=0）
- 耗时: 19.79s（开始 17:06:52）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 重启后 money 一致（首轮=77777）
  [OK] 重启后 items 一致（首轮={}）
  [OK] 重启后 skills 一致（首轮={'jibenquanjiao': {'exp': 1500）
  [OK] 重启后再次上传存档成功
--- 3. 第二次重启：连续两次进入后数据一致 ---
  [OK] 二次重启后握手成功
  [OK] download_user_file_2 再次下发角色
  [OK] 连续两次重启后 money 一致
  [OK] 连续两次重启后 items 一致
  [OK] 连续两次重启后 skills 一致
  最终角色: money=77777 items=0 项 skills=2 项
RESULT: PASS（21 项通过 / 0 项失败）
~~~

### 19. e2e_gui —— PASS

- 说明: UI-06C GUI 点击流端到端（offscreen 面板信号→原版模型 + 重启存档一致；自管 7900）
- 命令: `D:\software\python\python.exe pc_client/core/e2e_gui.py`
- 结果: PASS（rc=0）
- 耗时: 13.70s（开始 17:07:13）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] GUI 商店购买（银票 5000→4990 + 入包 +1）
  [OK] GUI 战斗入口演出（FightPanel 快照+结算弹窗）
  [OK] GUI 背包/属性面板回填真实角色
  首轮角色: money=12345 items=0 skills=2
  [OK] upload_user_file_3 存档落盘（saveStored=true）
--- 2. 重启：重建 GameHost 下载存档 → 核对 money/items/skills 一致 ---
  [OK] 重启后 GameHost 装配（download 角色）
  [OK] 重启后 money 一致
  [OK] 重启后 items 一致
  [OK] 重启后 skills 一致
  [OK] GUI 重启复核：HUD 显示下载角色
RESULT: PASS（16 项通过 / 0 项失败）
~~~

### 20. assets_extract —— PASS

- 说明: INT-04 资源解包（只读 APK → pc_client/assets，原子幂等）
- 命令: `D:\software\python\python.exe pc_client/assets_extract/run.py`
- 结果: PASS（rc=0）
- 耗时: 5.79s（开始 17:07:27）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] 图标解包 ≥10 张（64px，近方形武学/Buff 图标）
  [OK] 头像解包（64px，允许 0=纯文本降级）
  [OK] 世界地图缩略图 ≥10 张（长边 ≤320px）
  [OK] 音频解包（限量 ≤8，体积可控）
  [OK] 顶层 index.json 有效（schema + 4 分类）
  [OK] icons/index.json 条目数 == 实际文件数
  [OK] maps/index.json 条目数 == 实际文件数
  [OK] 产物总体积 < 8MB（入库体积可控）
  [OK] 未写回 APK（产物仅在 assets/）
  [commit] 原子替换/陈旧清理: {'icons': (160, 0), 'avatars': (40, 0), 'maps': (11, 0), 'audio': (8, 0)}
  summary: {'icons': 160, 'avatars': 40, 'maps': 11, 'audio': 8}
RESULT: PASS（10 项通过 / 0 项失败）
~~~

### 21. ui —— PASS

- 说明: UI-01 PyQt5 UI 框架 / 通用控件 / Lua 桥（默认无参 offscreen）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py`
- 结果: PASS（rc=0）
- 耗时: 3.71s（开始 17:07:34）
- 尾部关键输出（最后 12 行）:

~~~text
[6] demo 面板：一次 set_attr 后绑定字段刷新（真实属性链）
  [PASS] 面板初始 atk 与属性链一致
  [PASS] set_attr(secStr,30) 后 atk 刷新
  [PASS] 数值确实变化
  [PASS] effectStr = 45（原版公式）
[7] 关窗可退出且不挂线程
  [PASS] closeEvent 排空在途回调
  [PASS] bridge 已关闭
  [PASS] 关门后 post 被拒
  [PASS] 关门后计入 dropped
  [PASS] 无非守护残留线程
RESULT: PASS
~~~

### 22. ui_panels_a —— PASS

- 说明: UI-02 核心界面组 A（--panels A）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels A`
- 结果: PASS（rc=0）
- 耗时: 3.28s（开始 17:07:37）
- 尾部关键输出（最后 12 行）:

~~~text
  [PASS] 6 面板注册
  [PASS] 切换到 login 不崩
  [PASS] 切换到 hud 不崩
  [PASS] 切换到 attr 不崩
  [PASS] 切换到 bag 不崩
  [PASS] 切换到 skill 不崩
  [PASS] 切换到 meridian 不崩
  [PASS] 加点写回原版属性链
  [PASS] 存档落盘（role data 存在）
  [PASS] 读档返回 RoleData
  [PASS] 读档 secStr=30（Lua 侧核对）
RESULT: PASS
~~~

### 23. ui_panels_b —— PASS

- 说明: UI-03 核心界面组 B（--panels B，46 项）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels B`
- 结果: PASS（rc=0）
- 耗时: 10.95s（开始 17:07:41）
- 尾部关键输出（最后 12 行）:

~~~text
  [PASS] 导出 zip 含 RoleData.lua + userdefault.json
  [PASS] 导出文件名 fzjh_save_*.zip
  [PASS] 导入信号触发 Storage.import_zip（pc_save_zip）
  [PASS] zip 导出再导入：RoleData 全字段相等
  [PASS] 设置面板导出/导入结果回填
[B6] 活动/邮件/弹窗面板
  [PASS] 活动面板载入签到/月卡
  [PASS] 活动领取信号（签到）
  [PASS] 邮件面板载入邮件
  [PASS] 邮件读取信号
  [PASS] 通用弹窗队列 2 连弹（auto 应答）
RESULT: PASS
~~~

### 24. ui_panels_all —— PASS

- 说明: UI-05Z 聚合收口（--panels all：UI-01/A/B + lt_a..h 共 11 组 370 项）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels all`
- 结果: PASS（rc=0）
- 耗时: 69.87s（开始 17:07:52）
- 尾部关键输出（最后 12 行）:

~~~text
  [OK] UI-02 A          rc=0 PASS 29 项（3.4s）
  [OK] UI-03 B          rc=0 PASS 52 项（10.8s）
  [OK] UI-05A 武学养成      rc=0 PASS 26 项（4.8s）
  [OK] UI-05B 家园生活      rc=0 PASS 36 项（5.0s）
  [OK] UI-05C 比武PVP     rc=0 PASS 39 项（10.7s）
  [OK] UI-05D 挑战梦境      rc=0 PASS 27 项（5.2s）
  [OK] UI-05E 图鉴棋牌      rc=0 PASS 23 项（4.9s）
  [OK] UI-05F 经济长尾      rc=0 PASS 51 项（11.2s）
  [OK] UI-05G 社交系统      rc=0 PASS 24 项（5.2s）
  [OK] UI-05H 扫尾弹窗      rc=0 PASS 34 项（4.7s）
汇总: 11 组执行，11 组 PASS，0 组 FAIL，累计 370 项自检
RESULT: PASS
~~~

### 25. ui_fight_demo —— PASS

- 说明: UI-04 战斗演出（offscreen 事件驱动）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/fight_demo.py`
- 结果: PASS（rc=0）
- 耗时: 11.01s（开始 17:09:01）
- 尾部关键输出（最后 12 行）:

~~~text
  [PASS] 第1场有结算帧
  [PASS] 第1场跳过出结算
  [PASS] 第2场后台战斗完成
  [PASS] 第2场快照经 ui_bridge 主线程派发
  [PASS] 第2场有结算帧
  [PASS] 第2场跳过出结算
  [PASS] 第3场后台战斗完成
  [PASS] 第3场快照经 ui_bridge 主线程派发
  [PASS] 第3场有结算帧
  [PASS] 第3场跳过出结算
  [PASS] 无非守护残留线程
RESULT: PASS
~~~

### 26. core_loader —— PASS

- 说明: CORE-00 shim 装配 + 全局检查
- 命令: `D:\software\python\python.exe pc_client/core/loader.py`
- 结果: PASS（rc=0）
- 耗时: 0.87s（开始 17:09:12）
- 尾部关键输出（最后 7 行）:

~~~text
shims loaded : 7/7
lua runtime  : Lua 5.2 (52)
PC_CLIENT_DIR: E:/PythonProject/fzjh_re/pc_client
PC_ASSETS    : E:/PythonProject/fzjh_re/apk_decrypted/assets
globals check: 14/14 OK
SKILL_METHOD_TYPE_QUANJIAO = 1
RESULT: PASS
~~~

### 27. lua_host —— PASS

- 说明: lua_host 公式/属性宿主冒烟
- 命令: `D:\software\python\python.exe pc_client/lua_host.py`
- 结果: PASS（rc=0）
- 耗时: 1.50s（开始 17:09:13）
- 尾部关键输出（最后 12 行）:

~~~text
  exp=7         -> lv=7
  exp=8         -> lv=7
  exp=100000    -> lv=188
  exp=15001     -> lv=100
  exp=1875001   -> lv=500
--- 角色公式 RoleFormula ---
  lv           {'exp': 100000}                                         -> OK 95
  exp          {'lv': 50}                                              -> OK 15747
  kongfu       {'realNeigong': 300, 'realQinggong': 200, 'realWugong': 400, 'realZhaojia': 100, 'lv': 50} -> OK 127.77777777777777
  qiMax        {'age': 30, 'neiliMax': 500, 'factor': 50, 'neiLiLimit': 600, 'effectCon': 20, 'con': 30} -> OK 2379.8
  jiaLiMax     {'neigongLv': 100, 'prepareNeigongLv': 80}              -> OK 65
  neiLiLimit   {'neigongLv': 100, 'effectCon': 20, 'effectStr': 20, 'effectDex': 20} -> OK 2320.0000000000005
~~~

### 28. role_host —— PASS

- 说明: role_host 属性链 9 项对拍
- 命令: `D:\software\python\python.exe pc_client/role_host.py`
- 结果: PASS（rc=0）
- 耗时: 2.02s（开始 17:09:15）
- 尾部关键输出（最后 12 行）:

~~~text
  effectStr = str + 0.5*secStr         期望=35                   Lua=35                   OK
  effectDex = dex + 0.5*secDex         期望=22.5                 Lua=22.5                 OK
  atk（含 skillLv/factor/jiaLiAtk）       期望=580.4919479          Lua=580.4919479          OK
  def                                  期望=207.8444331          Lua=207.8444331          OK
  dodge                                期望=104.021728           Lua=104.021728           OK
  parry                                期望=151.875              Lua=151.875              OK
  Skill:getLv(15000)                   期望=99                   Lua=99                   OK
--- 动态改字段 setAttr("secStr", 30) ---
  effectStr（secStr=30 → 45）            期望=45                   Lua=45                   OK
  atk（secStr=30 重算）                    期望=648.7851182          Lua=648.7851182          OK
手算校验: 9/9 通过
RESULT: PASS
~~~

### 29. core_loop —— PASS

- 说明: CORE-04 主循环冒烟（MainLoop）
- 命令: `D:\software\python\python.exe pc_client/core/loop.py`
- 结果: PASS（rc=0）
- 耗时: 0.84s（开始 17:09:17）
- 尾部关键输出（最后 6 行）:

~~~text
协程执行开始：	smoke
协程执行完成：	smoke	耗时:	0
bus runtime stats: {'block_pool_count': 0, 'block_frames': 0, 'pool_count': 0, 'frame': 0, 'cs_count': 0, 'clock': 0, 'logic_frames': 0, 'errors': 0}
drained frames = 5 hits = 3 done = True
stats: {'block_pool_count': 0, 'block_frames': 5, 'pool_count': 0, 'frame': 5, 'cs_count': 0, 'clock': 0.08333333333333333, 'logic_frames': 0, 'errors': 0}
RESULT: PASS
~~~

