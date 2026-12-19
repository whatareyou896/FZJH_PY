# MOD-05 进度 · mod-05

## 做了什么
- 新增 `pc_client/probes/map/run.py`：用 BootRuntime（CORE-06 全全局装配）真实 require `app.models.map.Map/BaseMap/factory.MapFactory`，建 `fb01` 地图（45 房间）验证 **23 项 PASS**：
  - **地图节点图/移动**：Map:init 206 图、fb01 45 房间、link 构建、`getStep(01b→01c)=1`（相邻成功）、`getNearRooms` 含相邻与自身、远节点 `getStep(01b→01a)=2`；条件不足 `getCanCompleteConditionIndex=0`，满足后索引=1。
  - **行动力扣减**：原版 `role:addAttr("jing",-30/30)` 与 `tili -10`，经角色属性链验证。
  - **挂机 60s 产出**：`CalHangUpTaskRewards:setStartTime(1000)/setFinishTime(1060)` → pot=36.67 / exp=53.43 两条，120s 产出更大、雅士分段可执行。
  - **MapRole 状态**：`addRoomRole` 后 `getRoomRoleList` 含玩家、`checkRoleIsInRoom` 命中、MapStatusTagsService 挂载。
- 新增 `pc_client/shims/requests/mod_map.lua`（同步 `pm/shim_requests/`），登记 4 项缺口/记录。

## 怎么跑
- `D:/software/python/python pc_client/probes/map/run.py` → **RESULT: PASS（23/0），rc=0，两轮稳定**
- 回归 loader / role_host / probes/role / probes/fight 全 rc=0

## 未决 shim 缺口（PENDING，探针内兜底不阻塞）
- `Observable` 全局（BaseMap:ctor 需要，建议 CORE-06 boot 加 1 项）
- `getStep` 不可达目标死循环（原版逻辑，探针只测可达节点；后续寻路 UI 需加循环上限）
- `CalHangUpTaskRewards:getRewards` 首次返回 nil（原版 bug，探针调两次）
- Map 模块需 Decorator 等 Loader 全局（CORE-06 已覆盖，仅记录）

## 说明
- 官方 assets 的地图 id 与解剖版不同（fb01 在两版都有，但房间表纹理为中文非 UTF-8，探针用 Lua 侧拼 ASCII 输出规避 lupa 解码问题）。
- 未改公共 shim / 其他卡产物。
