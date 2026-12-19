# MOD-01 · 角色 / 装备 / 背包 / 物品（headless）

- 波次：W1　估时：5 人日　可选：False
- 依赖：CORE-02, CORE-04
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/role/**`
- `pc_client/shims/requests/mod_role.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 装备穿脱 + getCurrTypeByWeapon 切换武学类型
- 背包增删/堆叠/容量/物品字典
- Role_Item/Role_Weapon 全链断言

## 验收

- 默认档穿一把剑后 final_attr('atk') 与原版一致（手算或基线快照）
- 物品增删 8 例断言通过
- run.py 退出码 0

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/role/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 做角色/物品模块探针：范围 apk_official_decrypted/assets/src/app/models/role/(26.9k行,124文件，重点 Role_Item.lua 1670行、Role_Weapon、Role_Attr.lua 1176行、module/RoleModule_*)、models/item、models/bag、role/item。目标：在 headless（lupa lua51 + pc_client 现有宿主）下构造角色，验证 装备穿戴/卸下、武器类型推断（getCurrTypeByWeapon -> 剑法/刀法）、背包装入/取出/堆叠/容量、物品属性汇总，并断言 getFinalAttr。起点参考 pc_client/role_host.py 的 RoleHost/RoleHandle 用法（User:setRole 先于 init、每次访问前切 User）。缺的公共 shim 写 pc_client/shims/requests/mod_role.lua 并登记，不要改公共 shim。验收脚本 pc_client/probes/role/run.py 退出码 0。

## 收尾（照做）

1. `python pm/pm.py claim MOD-01 --agent <你的名字>`
2. 写 `pm/progress/MOD-01.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit MOD-01`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept MOD-01`
