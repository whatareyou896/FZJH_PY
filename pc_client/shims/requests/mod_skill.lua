-- shim 请求：mod_skill      （由模块 agent 写，core 合并进公共 shim 后标 .done）
-- 提交任务的 agent:  core    日期: 2026-12-19
-- 对应任务卡: MOD-02
--
-- 规则：
--   1. 只写"公共 shim 缺什么"，不要在这里重定义已存在的 shim
--   2. 每个缺口写清：触发点（哪个文件哪一行调用）/ 期望行为 / 建议实现位置
--   3. core 合并后：python pm/pm.py shim-done mod_skill

-- 背景：MOD-02 用官方 assets + role_bootstrap.minimalInit 构造 Role 后跑武学/技能探针。
--   官方启动链（Loader.lua）会注入一批全局，minimalInit 只覆盖属性链，不覆盖这些。
--   下面 4 个缺口都是"运行时全局缺失"，已由 CORE-06（core/boot.py + shim 补齐）解决：
--   boot.py 的 load_loader_globals 按 Loader 顺序注入，完整 Role:init() 已跑通。

-- [缺口 1] 符号: HttpManagerEx（全局）  ✅ 已解决（CORE-06 boot.py + 60_bus Game 桩）
--   落点: core/boot.py load_loader_globals 注入 `HttpManagerEx = require("app.extends.Http.HttpManager")`；
--         前置补 60_bus.lua 的 Game:getDomain（BaseHttp.init 在 require 期就调它）
--   触发点: apk_official_decrypted/assets/src/app/models/skill/skillBreakThrough/SkillBreakThroughSystem.lua:156/199
--           （skillBreakThrough / zhaoBreakThrough 内 HttpManagerEx:skillBreakThrough / :zhaoBreakThrough）
--           apk_official_decrypted/assets/src/app/models/ActiveSkillPractice/ActiveSkillPracticeModel.lua 多处
--   期望行为: 原版 HttpManager（app.extends.Http.HttpManager，Loader.lua:272 挂全局 HttpManagerEx）
--   建议位置: 归 CORE-05/06（50_net.lua 或 boot 阶段加载原版 HttpManager 并挂全局）
--   临时绕过（本模块探针里已用）: 探针 run.py 在 Lua 侧注入 HttpManagerEx 桩，捕获请求参数并同步回调

-- [缺口 2] 符号: Item（全局，原版 app.models.item.Item）  ✅ 已解决（CORE-06 boot.py）
--   落点: core/boot.py load_loader_globals 注入 `Item = require("app.models.item.Item")`
--   触发点: apk_official_decrypted/assets/src/app/models/role/Role_Item.lua:1190（getOneItemByKey 尾部 Item:getItemByKey）
--   期望行为: 全局 Item = require("app.models.item.Item")（原版 Loader 挂 cc.exports.Item）
--   建议位置: CORE-06 boot 阶段（Loader 等价物）
--   临时绕过: 探针 run.py 在 Python 侧 require 后挂 g.Item

-- [缺口 3] 符号: EMPTY_FUNC（全局空函数）  ✅ 已解决（CORE-06 00_env.lua）
--   落点: shims/00_env.lua 基础常量段新增 `EMPTY_FUNC = function() end`
--   触发点: apk_official_decrypted/assets/src/app/Definition.lua:39 定义；Role_Item:addItemCount 内 recordFun() 使用
--   期望行为: EMPTY_FUNC = function() end（原版 Definition.lua 由 Loader 加载）
--   建议位置: CORE-06 boot 阶段加载 Definition.lua（会一并带出大量常量全局）
--   临时绕过: 探针 run.py 在 Lua 侧 `EMPTY_FUNC = function() end`

-- [缺口 4] 符号: Role 需手动挂 _skillBreakThroughSys  ✅ 已解决（CORE-06 完整 Role:init）
--   落点: core/boot.py 走原版 User:loadRole（完整 Role:init，不再用 minimalInit 裁剪），
--         Role.lua:1438-1439 的 SkillBreakThroughSystem:create 自然执行
--   触发点: apk_official_decrypted/assets/src/app/models/role/Role.lua:1438-1439（Role:init 尾部创建）
--           但 minimalInit（role_bootstrap.lua）刻意跳过了它，导致 getSkillLvLimit/getSkillBreId 空指针
--   期望行为: Role:init 完整跑（含 SkillBreakThroughSystem:create）
--   建议位置: 属 role_bootstrap 裁剪决策（CORE-06 决定是否补回）；MOD-02 探针本地补 create
--   临时绕过: 探针 run.py 在 Lua 侧 `__R._skillBreakThroughSys = SkillBreakThroughSystem:create(__R)`
