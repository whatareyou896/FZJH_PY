# MOD-04 · 任务系统（headless）进度卡（mod-04）

## 做了什么

- `pc_client/probes/task/run.py`（新，33 项 PASS，退出码 0）：BootRuntime（官方 assets）+ 少林派 150 级角色
  （师门任务 100..200 级段每日 7 次）+ 固定时间 SetTime(1797687600)，覆盖 5 组验收：
  1. 主线 task16「飞贼横行」：接取（state=6/currTaskId=task16/startTime）→ 推进 1 步（Task:refreshTasks 归云庄·feizei 计数 0→1）→ 3 次完成 state=7 → submitTask → state=5(COOLDOWN)/dCount=1/zCount=1/currTaskId 清空；奖励入货币 exp+530/pot+292/yueli+5（同种子与公式对拍）+ 入包 tie115 失窃的包裹+1。
  2. 师门任务 TeacherTask（少林派）：initTeacherTask 3 候选 → receiveTaskByTaskId 接取（receiveTask/overTime/候选表移除）→ isComplete=Y → 交任务（addDevotePoint 桩 type=5 + 复刻 TeacherTaskLayer:getReward 成功回调）→ ContributionPoint 入账 / dCount+1 / receiveTask 清 0 / 奖励物品入包（shaolin1 等+1）。
  3. 师门建设任务 TeacherBuildSystem：getTeacherBuildInFo 写回 → startTeacherBuildTask 接取（isGuaJi/taskId/startTime）→ finishTeacherBuildTask 提交（guajiInfo 清空，taskNumDay/reputation/sgbpoint/renown 写回），请求序列 info/start/finish 正确。
  4. 日常任务 Task2（HangUpTaskSystem）：12 个任务、work 任务 10001「池边打鱼」workForTask（recordClickTask 桩）→ status=1 Cooldown / dailyWork=1 / startTime / exp+200 / role.hangUpTasks.__tasks["10001"] 落字段。
  5. 存档字段回写：User:saveRole() → DataBase:getRoleData() 读回 tasks.task16 / currTaskId / teacherTask(ContributionPoint,dCount,receiveTask,isComplete) / hangUpTasks 全部一致。
- 缺口登记 `pc_client/shims/requests/mod_task.lua`（同步 `pm/shim_requests/`）：Observable 全局缺失、Definition.PopText 走 UI 资源缺失（Layer/PartUI/PartUI.lua）、Role_Map:getCurrMap 需地图层（MOD-05）；另记 Definition 置 WEB_TIME=0 需 SetTime 同步。

## 怎么跑

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/task/run.py   # 33 项 PASS，退出码 0
```

## 未决 shim 缺口（探针内已本地兜底，不阻塞）

- `Observable`（建议 CORE-06 boot 的 load_loader_globals 补）
- headless 下 `PopText` 被 Definition 覆盖为 UI 实现（缺 Layer/PartUI/PartUI.lua）→ 建议静默层兜底
