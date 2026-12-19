# MOD-03 进度 · mod-03

## 做了什么
- 新增 `pc_client/probes/meridian/run.py`：5 子系统各 >=3 断言，共 **34 项 PASS**：
  - **经脉**：init 8 脉 / 等级曲线 / 穴道查询 / `acupointBreak` 冲穴成功 state 1→2 / **经脉印记 `dukangyin` 进 `final_attr('atk')`**（580.49→615.49，=ceil(base*0.06)）/ `getMeridianAttrValue`
  - **神兵**：SHENBINGSYS 开关 / 84 条特效表 / ATK 特效直算对拍（`floor(currStr*9+7*CN+100)`）/ 空效 0 / 特效反查 / **经 `_shenbingCache`→`RoleModule.getBuffAttr` 进 `final_attr('atk')`**（580.49→644.16；原版神兵本体在 `shenBingItems`，库存实例 effct1 不进 `getOneItemByKey` 原型表）
  - **拳脚**：`FistFootSystem:create/initData` 天赋字段 / 空 guajiInfo 语义 / 5 类合法分支 id / 技巧与角色特性资源可查
  - **自创**：两类武学 / ZhaoCreator setters + 序列化入口 / SkillCreator 模板 id
  - **领悟**：境界表 1..9 / 残页 657 种 / 常量表 / 私服 6 端点契约 + 客户端方法映射（只读核对）
- 新增 `pc_client/shims/requests/mod_meridian.lua`（同步 `pm/shim_requests/`），登记 5 类缺口。

## 怎么跑
- `D:/software/python/python pc_client/probes/meridian/run.py` → **RESULT: PASS（34/0），rc=0，两轮稳定**
- 关键回归全 rc=0：loader / role_host / probes/role / probes/skill / probes/fight

## 未决 shim 缺口（PENDING，探针内兜底不阻塞）
- 冲穴全局：`Audio` / `PopText` / `XingZhenEffects`（建议 10_cc.lua 静默层）
- `Record` 写档链：`DataBase` / `HttpManagerEx`（建议 CORE-01/06）
- `ShenBingEffct` 全局别名（Loader 职责，MOD-01 已登记同类）
- 领悟客户端主体只在私服 client_fz（官方 APK 无）→ 配置表 + 契约层验证；后续要跑状态机需纳 package.path

## 说明
- 官方 APK 无 `ActiveZhaoMeditateSystem`；领悟以配置表 + 私服契约核对替代，未在 headless 跑状态机（已在请求文件注明）。
- 神兵加成进 final_attr 走 shenBingItems 本体路径（`_shenbingCache`），非普通背包实例——已按原版语义验证。
