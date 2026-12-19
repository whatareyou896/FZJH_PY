# 进度卡 · CORE-01 · 存档持久化 / DataBase 真实化

- agent: core　状态: 完成　提交: 2026-12-19

## 做了什么

- 新建 `pc_client/core/storage.py`：`Storage`（saves 目录 / userdefault.json / luaTablePath 文件读写 / JMForLua 走 `jhserver/fz_crypto.py` JHHU02 hex 容器 / export_zip / import_zip / decode_role_text / apply_role_data）、`open_runtime()`、`lua_to_py/py_to_lua/norm_json`。**没有重写 DataBase**。
- 改写 `pc_client/shims/40_storage.lua` 为双模式：有 `_PC.storage` 时走**原版** `require("app.DataBase")` + 原版 `app.extends.md5` + 原版 `app.extends.tableToString`，只把 `cc.UserDefault` / `cc.FileUtils` / `JMForLua` 三个平台口换成本地实现；无 storage 时保持 CORE-00 内存桩（属性链裸运行时不受影响）。
- 新建 `pc_client/probes/storage/run.py`：父进程造档→落盘→导出，**子进程（全新解释器）**读档→重建 Role→比对，已 PASS。

## 怎么跑

`D:/software/python/python pc_client/probes/storage/run.py` → RESULT: PASS（父 14 项 + 子进程 16 项；子进程 VERIFY PASS）

## 关键结论 / 踩坑（下个 agent 必读）

1. **`pairs` 必须认 `__pairs`**（已作为 CORE-00H 热修打进 `00_env.lua`）：`third.inherit` 实例字段在 `rawget(self,"__inherit").values`，否则 `Role:trimRoleData()` 只输出 `__inherit`，存档变空壳。修后 RoleData=179 字段。
2. `lupa` 下 Lua 方法表调用注意 self：`Helper.tableCover(Helper, dst, src)`（Python 侧 `h.Helper['tableCover'](h.Helper, ...)`）。
3. `DB:getRoleData()` 在 lupa 下可能返回 tuple（`return nil, roleData` 分支）；当前落盘正确时返回单表。`storage.get_role_data` 直接返回原值，调用方注意 tuple。
4. 新运行时读档重建 Role 需 `g.Skill = g.require('app.models.skill.Skill')`（属性链引用全局 Skill；GameLua 已做，裸 open_runtime 没做）。
5. 读档重建属性链 = `Role.new()` → `Helper:tableCover(role, roleData)` → `role.id="wanjia"` → `User:setRole(role)` → `role_bootstrap.minimalInit(role)`（原版 `User:loadRole()` 的 `Role:init()` 全量版仍会拉 UI，等 CORE-02/06）。
6. 存档文件：`pc_client/saves/luaTablePath/<md5("RoleData")>` = `4f75b5f9bee488fcb0a552652e053765`（JHHU02 hex 密文）；`pc_client/saves/userdefault.json` = UserDefault kv。
7. zip 导入支持三类：PC 备份包（manifest+RoleData.lua+userdefault.json）/ 官服账号 v2 包（`roles/<rid>/save.json`）/ 裸包。**仓库里没有真实存档 zip**，v2 包是探针内合成的，待真实包到位后复测。

## 未决 / 缺口

- 真实 `fzjh_save_*.zip` 样本缺失（客户端导出格式在 native FzSaveShare，Lua 侧无源码）；拿到真实包后只需在 `import_zip` 加一分支。
- `Collection:memoryCheat` 记日志、`Account:uploadUserData` 未接（上传链属 CORE-05/06）。
- 存档 semver：`DataBase:setLuaTable(key, tb, ver)` 的 `ver` 传到 `jm_encrypt(version)` 目前忽略（统一 JHHU02）。
