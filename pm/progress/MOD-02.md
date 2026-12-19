# MOD-02 · 武学 / 技能（headless）进度卡

## 做了什么

- 新建 `pc_client/probes/skill/run.py`（MOD-02 探针），用官方 assets
  (`apk_official_decrypted/assets`) + `lua_host.GameLua` + `role_bootstrap.minimalInit`
  构造真实 Role，覆盖 5 组验收（18 项断言，全 PASS）：
  1. 经验曲线 `Skill:getExp/getLv/getNeedExp`（8+8 关键点 + 潜能差，与 Lua 对拍）
  2. 准备位 `Role_Skill:prepareSkill`（六类准备位 + 拳脚1清拳脚2 + 拳脚2依赖拳脚1）
  3. 等级上限联动（普通武学受角色等级截断、基本武学不受限、`getRealSkillLv`=基本/2+准备）
  4. 突破 `SkillBreakThroughSystem:skillBreakThrough`（材料扣减 + breId/Blevel/currencyVersion 写回）
  5. 自创武学入口 `SkillHelper` 的 id 互转 + 判自创
- 登记 4 个运行时全局缺口到 `pc_client/shims/requests/mod_skill.lua`

## 怎么跑

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/skill/run.py   # 退出码 0，18 项 PASS
```

## 未决 shim 缺口（详见 shims/requests/mod_skill.lua，归 CORE-06 boot 职责）

1. `HttpManagerEx` 全局（原版 app.extends.Http.HttpManager）——突破/陪练接口
2. `Item` 全局（app.models.item.Item）——Role_Item:getOneItemByKey 尾部引用
3. `EMPTY_FUNC` 全局（Definition.lua）——Role_Item:addItemCount 的 recordFun
4. `Role._skillBreakThroughSys`——minimalInit 跳过了创建，getSkillLvLimit/getSkillBreId 空指针

探针内均已用本地兜底（Lua 注入桩 / Python 侧挂全局）绕过，不阻塞验收。
