# MOD-10 进度 · mod-10

## 做了什么
- 新增 `pc_client/probes/challenge/run.py`：BootRuntime 全全局装配 + Lua 5.2，5 子系统各 ≥2 例共 **26 项 PASS**：
  - **挑战地图**：ChallengeMapBuilder 建图 hdfb0505（86 房间）、id/entryRoom1/getRoom 可查
  - **梦境**：DreamSystem:createMap(1) 建层（7 房间）、MAX_FLOOR 常量 + 楼层经验表 3 sheet、私服 dream_floor_complete/dreamworld_complete 契约
  - **传承**：Inherit 三方法齐备、createSeniorRole 可调用、nextRole 存档字段可持久化 + 私服契约（inheritCount+1/heir 清空）
  - **师门建设**：TeacherBuildSystem:create + familyId=youxia/gbpoint 写回 + 90 方法、Donate/Promote/ResManager 可 require、私服 get_teacherBuild_info 契约
  - **杂项**：challengemap_enter/finish+anecdote 契约、挂机 60s 产出 2 条（getRewards 调两次）、科举/图鉴模块可 require
- 新增 `pc_client/shims/requests/mod_challenge.lua`（同步 pm/shim_requests/），登记 5 项缺口/记录。

## 怎么跑
- `D:/software/python/python pc_client/probes/challenge/run.py` → **RESULT: PASS（26/0），rc=0，两轮稳定**
- 回归 loader / role_host / probes/role / probes/map 全 rc=0

## 未决 shim 缺口（PENDING，探针内兜底不阻塞）
- AchievementSystem 全局（DreamSystem:createMap 需要；建议 CORE-06 boot 补）
- WEB_TIME 需 SetTime（探针已 SetTime(1700000000)）
- CalHangUpTaskRewards:getRewards 首次 nil（原版 bug，调两次）
- nextRole 为服务端契约字段（未在 headless 跑真实传承写回，需私服 7900）
- ChallengeMap.room 加密表（next 返回函数，用 getRoom 取值）

## 说明
- 未改公共 shim / 其他卡产物；6 卡并行下只写自己的两个 owned_paths。
- 师门建设只补 MOD-04 未覆盖的字段/资源/契约部分（info/start/finish 与 TeacherTask 由 MOD-04 覆盖，本卡不重复）。
