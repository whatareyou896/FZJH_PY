-- pc_client/shims/requests/mod_meridian.lua —— MOD-03 经脉/神兵/拳脚/自创/领悟缺口请求
-- 提交后同步一份到 pm/shim_requests/；core 合并后执行 pm.py shim-done mod_meridian

-- [缺口 1] 冲穴运行时全局（Audio / PopText / XingZhenEffects）
-- 触发点：Meridian.lua:716-753 getRandomEventState —— 冲穴结果分支直接调
--   Audio:stopAllEffects / Audio:playEffect / PopText / XingZhenEffects:removeZouxueEffectByKey。
-- 期望行为：无头下 Audio 静默哑对象（stopAllEffects/playEffect 空函数）、
--   PopText 空函数、XingZhenEffects 桩（removeZouxueEffectByKey 空函数）。
-- 建议落点：10_cc.lua 静默 UI 层（与 ccui 哑对象同处）。
-- 探针内临时绕过：run.py build() 中 g.Audio / g.PopText / g.XingZhenEffects。

-- [缺口 2] Record 写档链（DataBase / HttpManagerEx）
-- 触发点：Meridian.lua:425 acupointBreak 调 Record:addRecordCount →
--   Record.lua:13 调 DataBase:getLuaTable/setLuaTable（nil）+ 满 10 条 HttpManagerEx:addRecordCount。
-- 期望行为：DataBase 提供 getLuaTable/setLuaTable 内存实现（或 CORE-01 真实存储挂载），
--   HttpManagerEx 在 headless 下为上报桩。
-- 建议落点：CORE-01 存储层 / CORE-06 boot 的 HttpManagerEx 桩。
-- 探针内临时绕过：run.py build() 中 g.DataBase / g.HttpManagerEx 空桩。

-- [缺口 3] ShenBingEffct 全局别名（Loader 职责，MOD-01 已登记过同一缺口）
-- 触发点：BaseItem.lua:1569（装备神兵时）/ RoleModule_GetBaseAttr_GetAtk:getBuffAttr。
-- 期望行为：Loader.lua 等价挂载全局 ShenBingEffct = require("app.models.ShenBing.ShenBingEffct")。
-- 建议落点：20_third.lua 别名或 CORE-06 boot 全局注入。
-- 探针内临时绕过：run.py g.ShenBingEffct。

-- [缺口 4] 神兵本体缓存语义（非阻塞，记录）
-- 现象：库存实例上的 effct1 在 getOneItemByKey 读原型表时丢失；
--   神兵本体在 role.shenBingItems，getOneItemByKey 优先读 role._shenbingCache。
-- 探针已按原版语义注入 _shenbingCache 验证 final_attr 加成链，无需 shim。

-- [缺口 5] 领悟客户端主体只在私服 client_fz（官方 APK 无）
-- 现象：app.models.skill.ActiveZhaoMeditate.ActiveZhaoMeditateSystem 在 apk_decrypted 无；
--   探针改为核对配置表（境界/残页/常量）+ 私服 insight.py 六个端点契约。
-- 建议：若后续要在 headless 跑领悟状态机，需把私服 client_fz 的该系统纳入 package.path（只读区）。

-- [lead 2026-12-20 09:10] 部分合并：PopText 静默已并入 boot.py；ShenBingEffct 已在 boot LOADER_GLOBALS。
-- 仍 PENDING 的缺口：Audio / XingZhenEffects 静默哑对象（建议 10_cc）；Record 写档链 DataBase:getLuaTable/setLuaTable + HttpManagerEx 桩。
