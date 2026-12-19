--[[
20_third.lua —— 原版 third/ 框架层（owner: core，CORE-03 完成）

现状：
  * 纯 Lua 模块全部直接 require 原版（apk_official_decrypted/assets/src/third/）：
    json / encryptor / Random / cache.lru / async / coroutine / module / http /
    dotween / tableProxy / TableToString / inherit / class / rx。
  * 宿主能力缺口只做“接tick/暴露别名”，不重写原版实现：
    - rx.CooperativeScheduler 挂到 _PC_CC 的每帧 tick（间隔 0），_PC_BUS.step(dt) 会间接驱动；
    - http 的 cc.XMLHttpRequest 属于 CORE-05 的网络层，本层只保证模块可 require；
    - dotween 无 UI 时按原版纯 Lua 逻辑运行（cc.Node 相关是 10_cc 的哑对象）。
  * 全局 `json` 由 CORE-01 的 40_storage.lua 负责（存档桩）；真实 JSON 在本层
    `third.json`，下游要用请 `require("third.json.json")`，避免跨卡改 40_storage.lua。

入口：third（全局注册表）+ inherit / assertIsInstance / NewClass / class / abstract 等原有全局。
依赖：00_env.lua、10_cc.lua。其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

local function req(name)
    local ok, mod = pcall(require, name)
    if not ok then
        print("20_third: require failed: " .. name .. " -> " .. tostring(mod))
        return nil
    end
    return mod
end

-- ===== 1. 原版 Loader.lua:242/253 定义的基础全局（保留原有行为）=====
local COCOS_CLASS = class  -- 00_env.lua 已通过 cocos/functions.lua 定义
inherit = inherit or req("third.inherit.inherit")
assertIsInstance = assertIsInstance or req("third.assertIsInstance.assertIsInstance")
NewClass = NewClass or req("third.class.NewClass")
local Abstract = req("third.class.abstract")
local Interface = req("third.class.interface")
newClass = newClass or NewClass
abstract = abstract or Abstract
interface = interface or Interface
-- 注意：NewClass 是 function 而非 table，原来的 pairs(NewClass) 循环是空操作；
-- class 保持 cocos 版（third.class.NewClass 放在 third 注册表里，两者不混用）。

-- ===== 2. third 全局注册表（唯一查询入口）=====
local T = rawget(_G, "third")
if type(T) ~= "table" then T = {} end
_G.third = T

T.inherit = inherit
T.assertIsInstance = assertIsInstance
T.NewClass = NewClass
T.class = {
    cocos = COCOS_CLASS,
    NewClass = NewClass,
    abstract = Abstract,
    interface = Interface,
}

-- json：真实实现（全局 json 是 CORE-01 的存档桩，勿混用）
T.json = req("third.json.json")

-- encryptor
local StringEncryptor = req("third.encryptor.StringEncryptor")
local NumberEncryptor = req("third.encryptor.NumberEncryptor")
T.encryptor = {
    Encryptor = req("third.encryptor.Encryptor"),
    StringEncryptor = StringEncryptor,
    NumberEncryptor = NumberEncryptor,
}

-- random / cache
T.Random = req("third.Random.Random")
T.cache = { lru = req("third.cache.lru") }

-- async / coroutine（60_bus.lua 复用同一批原版实现，这里只登记，不新建实例）
T.async = {
    AsyncFunction = req("third.async.AsyncFunction"),
    AsyncFunctions = req("third.async.AsyncFunctions"),
    AsyncConditionGroup = req("third.async.AsyncConditionGroup"),
}
T.coroutine = {
    Coroutine = req("third.coroutine.Coroutine"),
    CoroutinePool = req("third.coroutine.CoroutinePool"),
    CoroutineStack = req("third.coroutine.CoroutineStack"),
    PairsCoroutine = req("third.coroutine.PairsCoroutine"),
}

-- module
T.module = {
    Module = req("third.module.Module"),
    ModuleManager = req("third.module.ModuleManager"),
}

-- http：原版用 cc.XMLHttpRequest；无头下的真实请求由 CORE-05 的 net 层接管
T.http = {
    http = req("third.http.http"),
    Request = req("third.http.Request"),
}

-- dotween：原版是纯 Lua，无 UI 时依赖 10_cc 的 cc.Node 哑对象即可运行
T.dotween = {
    DoTween = req("third.dotween.DoTween"),
    Tween = req("third.dotween.Tween"),
    NumberTween = req("third.dotween.NumberTween"),
    Vector2Tween = req("third.dotween.Vector2Tween"),
    Constants = req("third.dotween.Constants"),
}

-- tableProxy / TableToString（TableProxy 会覆写 pairs/table.*，与真机行为一致）
T.tableProxy = req("third.tableProxy.TableProxy")
local TT = req("third.TableToString.TableToString")
if TT then
    T.tableToString = {
        encode = TT[1], decode = TT[2], coroutine = TT[3], raw = TT,
    }
else
    T.tableToString = { encode = function() return "" end, decode = function() return {} end }
end

-- rx：原版 RxLua（含 CooperativeScheduler），下面挂到主循环 tick
T.rx = req("third.rx.rx")

-- ===== 3. 原版常见全局别名（只填空缺，不覆盖别人）=====
local aliases = {
    Rx = T.rx,
    AsyncFunction = T.async.AsyncFunction,
    AsyncFunctions = T.async.AsyncFunctions,
    Encryptor = T.encryptor.Encryptor,
    Random = T.Random,
    LRU = T.cache.lru,
    Http = T.http.http,
}
for k, v in pairs(aliases) do
    if v ~= nil and rawget(_G, k) == nil then _G[k] = v end
end

-- ===== 4. rx 的 tick 驱动（按需挂载，避免污染 cc 调度器的空转计数）=====
local rx_sched
if T.rx and T.rx.CooperativeScheduler then
    rx_sched = T.rx.CooperativeScheduler.create()
    local raw_schedule = rx_sched.schedule
    local raw_update = rx_sched.update
    local CC = rawget(_G, "_PC_CC")
    local tick_handle = nil

    local function drop_tick_if_idle()
        if tick_handle ~= nil and rx_sched:isEmpty() then
            if CC and type(CC.unschedule) == "function" then CC.unschedule(tick_handle) end
            tick_handle = nil
        end
    end

    local function ensure_tick()
        -- interval=0 => 每帧触发；只有 rx 队列非空时才占一个 cc 任务，
        -- 空了立刻摘掉，保证 CORE-02/CORE-04 的“调度器无残留”断言不受影响。
        if tick_handle ~= nil or CC == nil or type(CC.schedule) ~= "function" then return end
        tick_handle = CC.schedule(function(dt)
            raw_update(rx_sched, dt)
            drop_tick_if_idle()
        end, 0, -1, 0, "script")
    end

    rx_sched.schedule = function(self, action, delay)
        local sub = raw_schedule(self, action, delay)
        ensure_tick()
        return sub
    end

    T.rx.scheduler = rx_sched
    _PC_RX = {
        scheduler = rx_sched,
        update = function(dt) raw_update(rx_sched, dt); drop_tick_if_idle() end,
        schedule = function(action, delay) return rx_sched:schedule(action, delay) end,
        isEmpty = function() return rx_sched:isEmpty() end,
    }
end

-- ===== 5. 加密表加载器：解密后的 Lua 是明文，直接 require =====
function requireWithEncrypt(name)
    return require(name)
end

return true
