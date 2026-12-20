# 回归测试报告（INT-02 / INT-02H / INT-02I / INT-02J）

- 时间: 2026-12-20 15:21:14
- 解释器: `D:\software\python\python.exe`（Python 3.12.7）
- 工作目录: `E:/PythonProject/fzjh_re`
- 命令: `D:\software\python\python.exe pc_client/run_tests.py`
- 套件: 全量 28 项（本次执行 5 项；INT-02H 补 biwu/challenge/activity，INT-02I 补 homeland/ui_panels_b，INT-02J 补 e2e/assets_extract）
- 互斥锁: 已获取套件互斥锁 .fzjh_suite.lock（pid=12952）
- 判定: 每项退出码为 0 且输出无 `RESULT: FAIL` 行才算 PASS
- 结果: **FAIL** — 通过 4 / 失败 1，总耗时 98.81s
- 环境清理: 无残留（无需清理）

## 汇总

| # | 名称 | 说明 | 结果 | 耗时 | 命令 |
|---|---|---|---|---|---|
| 1 | `ui_panels_a` | UI-02 核心界面组 A（--panels A） | PASS | 3.03s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels A` |
| 2 | `ui_panels_b` | UI-03 核心界面组 B（--panels B，46 项） | PASS | 11.19s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels B` |
| 3 | `ui_panels_all` | UI-05Z 聚合收口（--panels all：UI-01/A/B + lt_a..h 共 11 组 370 项） | **FAIL** | 72.22s | `D:\software\python\python.exe pc_client/probes/ui/run.py --panels all` |
| 4 | `ui_fight_demo` | UI-04 战斗演出（offscreen 事件驱动） | PASS | 10.88s | `D:\software\python\python.exe pc_client/probes/ui/fight_demo.py` |
| 5 | `core_loader` | CORE-00 shim 装配 + 全局检查 | PASS | 0.87s | `D:\software\python\python.exe pc_client/core/loader.py` |

## 详情

### 1. ui_panels_a —— PASS

- 说明: UI-02 核心界面组 A（--panels A）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels A`
- 结果: PASS（rc=0）
- 耗时: 3.03s（开始 15:21:14）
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

### 2. ui_panels_b —— PASS

- 说明: UI-03 核心界面组 B（--panels B，46 项）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels B`
- 结果: PASS（rc=0）
- 耗时: 11.19s（开始 15:21:17）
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

### 3. ui_panels_all —— FAIL

- 说明: UI-05Z 聚合收口（--panels all：UI-01/A/B + lt_a..h 共 11 组 370 项）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/run.py --panels all`
- 结果: FAIL（rc=1，退出码 1）
- 耗时: 72.22s（开始 15:21:28）
- 尾部关键输出（最后 20 行）:

~~~text
== UI-05Z 聚合收口：--panels all（逐个真实执行 11 组）==
  [OK] UI-01 默认         rc=0 PASS 29 项（3.3s）
  [OK] UI-02 A          rc=0 PASS 29 项（3.2s）
  [OK] UI-03 B          rc=0 PASS 52 项（10.7s）
  [OK] UI-05A 武学养成      rc=0 PASS 26 项（4.7s）
  [OK] UI-05B 家园生活      rc=0 PASS 36 项（5.2s）
  [FAIL] UI-05C 比武PVP     rc=1 FAIL 38 项（12.0s）
      |   [OK] 守卫拦截非本机连接 == 0（运行期）
      |   [OK] 所有连接目标均为本机（127.0.0.1/::1/localhost）
      |   [OK] 未连接官方 119.23.215.99:9529
      |
      | RESULT: FAIL（38 项通过 / 1 项失败）
      | FAILED: ['服务端 biwu_state.lunjian_records 计数 +1（真实落盘状态变化）']
  [OK] UI-05D 挑战梦境      rc=0 PASS 27 项（5.2s）
  [OK] UI-05E 图鉴棋牌      rc=0 PASS 23 项（4.8s）
  [OK] UI-05F 经济长尾      rc=0 PASS 51 项（12.2s）
  [OK] UI-05G 社交系统      rc=0 PASS 24 项（5.6s）
  [OK] UI-05H 扫尾弹窗      rc=0 PASS 34 项（5.0s）
汇总: 11 组执行，10 组 PASS，1 组 FAIL，累计 369 项自检
RESULT: FAIL
~~~

### 4. ui_fight_demo —— PASS

- 说明: UI-04 战斗演出（offscreen 事件驱动）
- 命令: `D:\software\python\python.exe pc_client/probes/ui/fight_demo.py`
- 结果: PASS（rc=0）
- 耗时: 10.88s（开始 15:22:41）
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

### 5. core_loader —— PASS

- 说明: CORE-00 shim 装配 + 全局检查
- 命令: `D:\software\python\python.exe pc_client/core/loader.py`
- 结果: PASS（rc=0）
- 耗时: 0.87s（开始 15:22:52）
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

