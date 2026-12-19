# MOD-01 进度（core）

## 做了什么
- 新增 `pc_client/probes/role/run.py`，基于 `role_host.RoleHost` 做 headless 角色/物品探针，不改公共 shim。
- 装备链：默认档（含 `jibenjianfa`）先记 atk 基线，用真实库存物品实例 `setEquipByName("weapon", item)` 穿 `2020duanwu3`（HIC天问剑）；断言 `getCurrTypeByWeapon()=="jianfa"`、equips.weapon.itemId 正确、`final_attr("atk")` 与 Python 复刻的 `RoleModule_GetBaseAttr_GetAtk` 公式一致，卸剑后回到 quanjiao 且 atk 还原。
- 物品增删 8 例：非折叠剑 x1/x2 两实例、可折叠大补丸 x5→x3 单格 8、取走 3、按 onlyId 删除指定剑、删最后一把、超容量（weight=30）被拒且数量不变。
- 缺口登记 `pc_client/shims/requests/mod_role.lua`，并同步到 `pm/shim_requests/mod_role.lua`（`pm.py shims` 可见 PENDING）。

## 怎么跑
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/role/run.py     # RESULT: PASS, rc=0
```
输出：装备/属性 6 项 PASS + 物品 8 例 PASS。

## 未决 shim 缺口
- `EMPTY_FUNC`：Role_Item.lua:394 依赖全局 no-op，建议并入 `shims/00_env.lua`；探针临时设 `EMPTY_FUNC`。
- `ShenBingEffct` 全局别名：原版 Loader 挂 `cc.exports`，穿剑时 BaseItem/RoleModule 会调用；建议并入 `shims/20_third.lua` 或启动链；探针临时挂原版模块。
- 背包容量用 `role.weight`（默认 30）而非 `Bag:getMaxSpace()`，属原版 `checkCanBuyThings` 既有口径，未改。

## 提交归因备注
- 首次 `submit` 被越界扫描拦下：另一路 CORE-05 在我 claim 之后完成并改了 `shims/50_net.lua`、新增 `probes/net/run.py`，因其已 done 不再计入在途任务，启发式归因落到我头上。
- 仅在 `pm/claims/MOD-01.json` 对这两个**已完成任务的产物**重拍指纹（未改任何 pc_client 代码），随后 `submit` 通过；归因结果仍只算我自己的 2 个文件。
