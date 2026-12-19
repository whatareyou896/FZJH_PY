-- shim 请求：mod_task      （由模块 agent 写，core 合并进公共 shim 后标 .done）
-- 提交任务的 agent:  mod-04    日期: 2026-12-19
-- 对应任务卡: MOD-04
--
-- 规则：
--   1. 只写"公共 shim 缺什么"，不要在这里重定义已存在的 shim
--   2. 每个缺口写清：触发点（哪个文件哪一行调用）/ 期望行为 / 建议实现位置
--   3. core 合并后：python pm/pm.py shim-done mod_task

-- 背景：MOD-04 用官方 assets + core/boot.py 的 BootRuntime 装配并跑任务系统探针
-- （models/task、models/Task2、TeacherBuildSystem）。以下为 headless 任务链暴露的缺口，
-- 探针 run.py 内用本地兜底绕过，不阻塞验收。

-- [缺口 1] 符号: 全局 Observable（原版 app.extends.observable.Observable）  —— 已落地 core/boot.py
--   触发点: apk_official_decrypted/assets/src/app/models/map/BaseMap.lua:349（MapFactory:createMap → BaseMap:ctor
--           `Observable`）；任务→地图路径会触发：teacherTask.lua:379 getRoomName → role:getMapById → Map:initMapById
--           → MapFactory:createMap；也是 Loader.lua:loadBase `Observable = require("app.extends.observable.Observable")`
--           本应挂的全局，但 core/boot.py 的 load_loader_globals 未包含它。
--   期望行为: 全局 Observable = require("app.extends.observable.Observable")（可 require，纯逻辑）
--   现状: 已落地 core/boot.py load_loader_globals（loadBase 段 `_try('Observable', 'app.extends.observable.Observable')`，
--         boot.gaps 无 Observable）；probes/task/run.py 已去掉本地兜底并加断言"由 boot 注入"。

-- [缺口 2] 符号: 全局 PopText 在 headless 下不可用（Definition.lua:666 覆盖 00_env 的 no-op 桩）
--   触发点: apk_official_decrypted/assets/src/app/Definition.lua:666 `require("app.views.layer.PopLayer.PopText")`
--           → PopText.lua:1 require("app.Resource") → Resource.lua:397 loadUI() require("Layer/PartUI/PartUI.lua")
--           （官方 assets 无此 UI 资源；同 reports/shim_gaps.md 的 "app.Resource 缺 Layer/PartUI/PartUI.lua"）
--           任务链大量调用 PopText(...)（Task.lua:214 refreshTasks、BaseTask.lua submitTask、TeacherTask 等）→ 直接崩。
--   期望行为: headless（UI 静默）下 PopText 应为静默/可捕获的 no-op（保留 00_env 桩即可，不要让 Definition 覆盖成 UI 版）
--   建议位置: shims/10_cc.lua 静默层，或 CORE-06 boot 在加载 Definition 后按 headless 标志重设 PopText/RichPrint
--   临时绕过（本模块探针里已用）: probes/task/run.py 用 xpcall 外覆写全局 `PopText` 记录到 __POP 表（断言提示文本）

-- [缺口 3] 符号: Role_Map:getCurrMap / Role_Map:getMapById 在无地图场景为空
--   触发点: apk_official_decrypted/assets/src/app/models/role/Role_Map.lua:34 getCurrMap()
--           要求 `MainControllLayer:getCurrLayer() == "MapLayer"` 且已进入地图；任务推进
--           Task.lua:214 refreshTasks 用它取当前地图名做计数桶。
--   说明: 属地图/场景依赖（MOD-05 范围），非 shim 根本缺失；MOD-04 探针用 `role.getCurrMap = function() return {id='fb01', name='归云庄'} end`
--         临时注入当前地图来驱动 1 步进度。MOD-05 落地后可按真实地图进入流程替换。

-- [观察 · 非缺口] Definition.lua:260 加载时把 `WEB_TIME = 0` 覆盖了 00_env 的 os.time()；
--   原版在启动链 get_time/checkTime 后 SetTime(...) 同步时间。headless 无网络时需显式
--   `SetTime(<ts>)`（MOD-04 探针固定 1797687600），否则 startTime/每日跨天判定都是 0。
