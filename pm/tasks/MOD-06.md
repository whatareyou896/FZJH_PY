# MOD-06 · 战斗系统（FightSystem headless，最大单体）

- 波次：W3　估时：12.5 人日　可选：False
- 依赖：CORE-02, CORE-04, MOD-01, MOD-02
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/fight/**`
- `pc_client/shims/requests/mod_fight.lua`
- `pc_client/core/fight_bridge.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- FightRunner:newRun() -> BattleSystem -> 回合驱动 -> 结算，全程无真实 UI
- setRandomSeed 固定种子可复现
- FightRole.Veiws/UICtrl(7.9k+7.1k) 用哑对象/事件 sink 绕过
- PvE 结算写回 Role
- 战斗事件流输出（供 UI-04 用）

## 验收

- 同存档+同种子 3 场，逐回合伤害/血量与基线一致（自建快照后可复跑）
- FightFormula 关键公式 5 例对拍（calAutoZhaoQiDamageAttackValue 等）
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/fight/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做战斗系统 headless 探针：范围 apk_official_decrypted/assets/src/app/FightSystem/(82.9k行,620文件：FightRunner、Fight/BattleSystem.lua、FightFormula.lua 1485行、FightRole/AttackSystem、FightRole/CharacterBuff、FightBuff/、FightSkill/、BattleActions/、Veiws/、UICtrl/)、models/fight/(16.5k,37)、models/Buff/(2.2k,19)。参考 reports/战斗系统.md（状态机、动作队列、公式、随机种子）。目标：无 UI 下把一场 PvE 战斗从 newRun 跑到结算，事件以回调/sink 输出（不依赖 ccui 节点），随机数用固定种子可复现，结果写回 Role。Veiws/UICtrl 里的 ccui 调用用 CORE-02 的静默哑对象吞掉。缺的公共 shim 写 pc_client/shims/requests/mod_fight.lua。验收 pc_client/probes/fight/run.py：固定种子 3 场输出逐回合日志并退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-06 --agent <你的名字>`
2. 写 `pm/progress/MOD-06.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-06`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-06`
