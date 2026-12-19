# MOD-06 进度 · core（demo 阶段）

## 做了什么
- **一场完整 PvE 战斗已无头跑通**：`pc_client/probes/fight/headless_fight.lua` 仿 `FightRunner:newRun`（玩家 vs 克隆人，去掉 FightMainView/cc.Director/Game:schedule）：
  - `HeadlessUpdater`：复刻 `LocalUpdater` 逻辑帧语义（LOGIC_FPS=10、帧数据槽、sendPlayerPrepOperation），由宿主逐帧 `step()` 驱动；
  - `EventSink`：替代 FightMainView 的事件回收站（addViewEvent 收集战斗事件流，seed=42 一场 4526 条，供 UI-04）；
  - `runUntilFinish`（帧上限保护）→ FINISH 后走 `fight:fightEnd()` destory 链；`writeBack` 把战斗末 qi/neili/tili 写回 Role。
- **AnimResManager 无头桩**（`installAnimResStub`，package.preload 注入）：原版 `initAnimResInfo` 依赖 spine38，无头时空表全 assert；桩用 `animRes` 数据表直查建索引，时长/事件/位移（纯表现数据）合成固定值——伤害与命中走数据表，确定性不受影响。
- `pc_client/probes/fight/run.py`：公式对拍 7 例 + 完整战斗 + 复现性 + 写回自检。

## 怎么跑（验收命令）
- `D:/software/python/python pc_client/probes/fight/run.py` → **RESULT: PASS，rc=0，两轮稳定**
  - [1] FightFormula 对拍 7/7（qiDamage/disability/qiMax/dodge/parry/neiliCost/tiliCost，常量从 BattleConstConf 实取，含 parry 取 target:getHitForce 的原版笔误照录）
  - [2] seed=42 一场：1851 逻辑帧、LOSE、事件 4526，战报 {frame, playersStatus, winner} 完整
  - [3] 同存档+同种子 3 场：帧数/结果/逐帧 qi 轨迹哈希完全一致
  - [4] seed=123 → 1653 帧不同轨迹（随机性 sanity）
  - [5] 写回：role.qi 800→0 == 玩家战斗末 qi

## 未决 shim 缺口（已登记 shims/requests/mod_fight.lua）
- AnimResManager spine 依赖（PENDING，探针内 package.preload 桩闭环；建议落 CORE-02/06）
- LogSystem.enabled 关 FightLog（原版已支持，仅记录）

## 后续（正式版增量，未做）
- NPC 对手（NpcAttr/NPCBuilder）与真实敌人构建——当前对手是玩家克隆（FightRunner.newRun 同款拓扑）；难度/胜负平衡待 NPC 数据接入
- 主动技能操作命令流（pushCharacterOperationAction）注入、逃跑/易武/恢复路径
- 战斗事件流的 UI-04 结构化导出（当前为对象数组）
