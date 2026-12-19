--[[
60_bus.lua —— 事件/协程底座（owner: core，CORE-04 真实化；对应原版 third/coroutine + MessageCenter + Game 钩子）

一、socket 最小兼容（原版 Coroutine / AsyncFunction / CoroutineStack 都调 socket.gettime）
    socket.gettime()：优先宿主注入的全局 PC_WALLTIME（core/loop.py 配 time.time），否则 os.clock()
    socket.sleep(n)：no-op

二、原版协程设施（全部直接 require 原版实现，不重写）：
    MainCoroutinePool = require("third.coroutine.CoroutinePool"):create()
        每帧 update(dt) → doUpdate：只 resume 队首协程一次；返回 false 即完成并移出。
        add(name, func, ...)  —— 首帧把 ... 传给 func；之后每帧 resume 一次，func 内 coroutine.yield() 让出
        addAsync(name, func, ...) —— 经 AsyncFunction:create(func,{...}):await() 包装
        contains(name) / count() / remove(name) / removeByIndex(i)
    BlockCoroutinPool = require("third.coroutine.CoroutinePool"):create()   （与 Loader.lua:278 一致）
    CoroutineStack    = require("third.coroutine.CoroutineStack")
        Game:addBlockAsyncFunc(name, fn) → CoroutineStack:push(name, fn)：阻塞协程栈（单帧内串行）；
        在协程内再次 push 会嵌套进当前栈并在 yield 处等待内层跑完（与原版逐行一致）。
    说明：以上原版代码在 xpcall 包裹的函数体里 coroutine.yield()，需要 Lua 5.2+（真机 LuaJIT 语义）；
          本项目运行时已由 CORE-04 统一切到 lupa.lua52（见 00_env.lua 头注 / core/loader.py）。

三、MessageCenter：原版 app/MessageCenter.lua 广播（addListener / removeListener / removeObjListener /
    notify / clearAllListener；原版 Definition.lua:5 也是全局 MessageCenter = require("app.MessageCenter")）。

四、Game 钩子桩（仅当全局 Game 尚不存在/是空表时挂方法；CORE-06 载入原版 app.models.game.Game 后会整体替换）：
    Game:addBlockAsyncFunc(name, asyncFunc, inRootFunc) → CoroutineStack:push(name, asyncFunc)（同 Game.lua:330）
    Game:setLogicLoop(fn) / Game:setRenderLoop(fn)      保存到 Game.__logicLoop / Game.__renderLoop
    Game:schedule(fn, ft) / Game:unschedule(h) / Game:unscheduleAll()
                                                        走 app.controllers.scheduler（scheduleGlobal → _PC_CC.tasks）
    Game:setTime(t)                                     记录 __time（Definition.SetTime 会调用）

五、MainControllLayer 最小钩子（仅当全局不存在时）：
    pauseUpdate / resumeUpdate / isUpdate / isSwitching / getLayer / getCurrLayer / create

六、主循环步进（Lua 控制面 `_PC_BUS`，core/loop.py 的 MainLoop 只转发到这里）：
    _PC_BUS.step(dt)     —— 完整一帧，等价原版 Game:load 的 scene 每帧回调 + CORE-02 调度器：
        1) _PC_CC.tick(dt)                              先跑 cocos 调度器/节点 schedule
        2) if CoroutineStack:resume() then 阻塞协程占用本帧
           else (Game.__logicLoop or defaultLogic)(dt)  默认 defaultLogic = MainCoroutinePool:update + BlockCoroutinPool:update
        3) Game.__renderLoop(dt)                        有则调用
        返回 本帧调度触发数, 是否阻塞
    _PC_BUS.set_logic_loop(fn) / set_render_loop(fn)    编程式设置（优先于 Game.__logicLoop）
    _PC_BUS.add_block(name, fn)                         → CoroutineStack:push
    _PC_BUS.add_coroutine(name, fn, ...)                → MainCoroutinePool:add
    _PC_BUS.count() → 阻塞栈协程数；pool_count() / pending() / stats() / reset() / clock / frame

依赖：00_env / 10_cc / 20_third / 30_helper / 40_storage。其他 agent 只读；缺口写 shims/requests/<module>.lua。
]]

local M = {}
_PC_BUS = M

-- ===== 1. socket 最小兼容 =====
socket = socket or {}
if socket.gettime == nil then
    function socket.gettime()
        local f = rawget(_G, "PC_WALLTIME")
        if f ~= nil then
            local ok, v = pcall(f)
            if ok and type(v) == "number" then return v end
        end
        return os.clock()
    end
end
if socket.sleep == nil then
    function socket.sleep(n) end
end
-- 原版 app/Definition.lua:1 有 `require("socket")`，把全局 socket 表注册进 package.loaded 供其 require
package.loaded["socket"] = socket

-- ===== 2. 原版协程设施 =====
MainCoroutinePool = MainCoroutinePool or require("third.coroutine.CoroutinePool"):create()
BlockCoroutinPool = BlockCoroutinPool or require("third.coroutine.CoroutinePool"):create()
CoroutineStack = CoroutineStack or require("third.coroutine.CoroutineStack")

-- ===== 3. MessageCenter =====
MessageCenter = MessageCenter or require("app.MessageCenter")

-- ===== 4. Game 钩子桩（只补缺失方法，不覆盖原版）=====
if type(rawget(_G, "Game")) ~= "table" then
    Game = {}
end
do
    local G = Game
    if rawget(G, "__schedulerHandleList") == nil then G.__schedulerHandleList = {} end
    if G.addBlockAsyncFunc == nil then
        -- 与 app/models/game/Game.lua:330 完全一致
        function G:addBlockAsyncFunc(name, asyncFunc, inRootFunc)
            CoroutineStack:push(name, asyncFunc)
        end
    end
    if G.setLogicLoop == nil then
        function G:setLogicLoop(func)
            assert(type(func) == "function", "func must be a function")
            self.__logicLoop = func
        end
    end
    if G.setRenderLoop == nil then
        function G:setRenderLoop(func)
            assert(type(func) == "function", "func must be a function")
            self.__renderLoop = func
        end
    end
    if G.schedule == nil then
        -- 与 Game.lua:671 一致：scheduler.scheduleGlobal + 句柄登记
        function G:schedule(func, ft)
            local scheduler = require("app.controllers.scheduler")
            local handle = scheduler.scheduleGlobal(func, ft)
            table.insert(self.__schedulerHandleList, handle)
            return handle
        end
        function G:unschedule(handle)
            local scheduler = require("app.controllers.scheduler")
            scheduler.unscheduleGlobal(handle)
            for i = #self.__schedulerHandleList, 1, -1 do
                if handle == self.__schedulerHandleList[i] then
                    table.remove(self.__schedulerHandleList, i)
                    break
                end
            end
        end
        function G:unscheduleAll()
            local scheduler = require("app.controllers.scheduler")
            for i, handle in ipairs(self.__schedulerHandleList) do
                scheduler.unscheduleGlobal(handle)
            end
            self.__schedulerHandleList = {}
        end
    end
    if G.setTime == nil then
        function G:setTime(time) self.__time = time end
        function G:getTime() return self.__time or WEB_TIME end
    end
    if rawget(G, "_currFrame") == nil then G._currFrame = 0 end
    -- ===== 启动链缺口（CORE-06）：原版 BaseHttp.init()/HttpManager 在模块加载期就调用 =====
    --   原版 Game.lua:getDomain() 在 windows 平台读 WConfig.url/port，否则 UpdateManager:getDomain()；
    --   headless 下直接回私服地址（可被 boot.py 用 g.Game.domain / WConfig 覆盖）。
    if G.getDomain == nil then
        local _domain = rawget(_G, "PC_NET_ROOT") or "http://127.0.0.1:7900/"
        function G:getDomain() return self.domain or _domain end
        function G:setDomain(d) self.domain = d end
    end
    if G.getPlatformId == nil then
        function G:getPlatformId() return "windows" end
    end
    if G.getVersion == nil then
        function G:getVersion() return "1.0.0" end
    end
    if G.getChannelId == nil then
        function G:getChannelId() return "" end
    end
    if G.getPackageId == nil then
        function G:getPackageId() return "" end
    end
    if G.isTesting == nil then
        function G:isTesting()
            local d = self:getDomain() or ""
            return string.find(d, "fzjh.test.") ~= nil
        end
    end
end

-- ===== 5. MainControllLayer 最小钩子（UI 实例由 CORE-06/ControllLayer 创建后替换）=====
if type(rawget(_G, "MainControllLayer")) ~= "table" then
    MainControllLayer = {
        _isUpdateLayer = true,
        _layers = {},
    }
    function MainControllLayer:create() return self end
    function MainControllLayer:pauseUpdate() self._isUpdateLayer = false end
    function MainControllLayer:resumeUpdate() self._isUpdateLayer = true end
    function MainControllLayer:isUpdate() return self._isUpdateLayer ~= false end
    function MainControllLayer:isSwitching() return false end
    function MainControllLayer:getLayer(name) return self._layers[name] end
    function MainControllLayer:getCurrLayer() return self._currLayer end
end

-- ===== 6. 主循环 =====
M.frame = 0
M.clock = 0
M.block_frames = 0
M.logic_frames = 0
M.logic_loop = nil      -- 优先于 Game.__logicLoop
M.render_loop = nil
M.errors = {}           -- 记录协程栈/主循环里抛出的错误（xpcall 已打印，这里留痕便于自检）

local function is_fn(f)
    local t = type(f)
    return t == "function" or t == "userdata"
end

function M.set_logic_loop(fn)
    M.logic_loop = fn
end

function M.set_render_loop(fn)
    M.render_loop = fn
end

function M.get_logic_loop()
    if is_fn(M.logic_loop) then return M.logic_loop end
    local G = rawget(_G, "Game")
    if type(G) == "table" and is_fn(rawget(G, "__logicLoop")) then return rawget(G, "__logicLoop") end
    return nil
end

local function get_render_loop()
    if is_fn(M.render_loop) then return M.render_loop end
    local G = rawget(_G, "Game")
    if type(G) == "table" and is_fn(rawget(G, "__renderLoop")) then return rawget(G, "__renderLoop") end
    return nil
end

-- 默认逻辑循环（ControllLayer 未接入时）：驱动两个原版协程池
function M.default_logic(dt)
    MainCoroutinePool:update(dt)
    BlockCoroutinPool:update(dt)
end

function M.add_block(name, fn)
    return CoroutineStack:push(name, fn)
end

function M.add_coroutine(name, fn, ...)
    return MainCoroutinePool:add(name, fn, ...)
end

function M.count()
    return CoroutineStack:count()
end

function M.pool_count()
    return MainCoroutinePool:count()
end

function M.pending()
    return CoroutineStack:count() + MainCoroutinePool:count() + BlockCoroutinPool:count()
end

--- 完整一帧：先 cc 调度器，再阻塞协程栈/逻辑循环/渲染循环。
-- @return fired(本帧调度触发数), busy(是否阻塞协程占用本帧)
function M.step(dt)
    dt = tonumber(dt) or (1 / 60)
    M.clock = M.clock + dt
    M.frame = M.frame + 1
    local G = rawget(_G, "Game")
    if type(G) == "table" and rawget(G, "_currFrame") ~= nil then
        G._currFrame = G._currFrame + 1
    end

    -- 1) cocos 调度器 / 节点 schedule（CORE-02）
    local fired = 0
    local ccrt = rawget(_G, "_PC_CC")
    if type(ccrt) == "table" and type(ccrt.tick) == "function" then
        fired = tonumber(ccrt.tick(dt)) or 0
    end

    -- 2) 原版 Game:load 语义：阻塞协程栈优先；没有阻塞才跑逻辑循环
    local ok, busy = pcall(CoroutineStack.resume, CoroutineStack)
    if not ok then
        M.errors[#M.errors + 1] = { where = "CoroutineStack:resume", msg = tostring(busy) }
        busy = false
    end
    if busy then
        M.block_frames = M.block_frames + 1
    else
        M.logic_frames = M.logic_frames + 1
        local lf = M.get_logic_loop() or M.default_logic
        local ok2, err2 = pcall(lf, dt)
        if not ok2 then
            M.errors[#M.errors + 1] = { where = "logic_loop", msg = tostring(err2) }
        end
    end

    -- 3) 渲染循环（哑：无 UI 时通常为 nil）
    local rf = get_render_loop()
    if rf then
        local ok3, err3 = pcall(rf, dt)
        if not ok3 then
            M.errors[#M.errors + 1] = { where = "render_loop", msg = tostring(err3) }
        end
    end

    return fired, busy and true or false
end

function M.stats()
    return {
        frame = M.frame, clock = M.clock,
        block_frames = M.block_frames, logic_frames = M.logic_frames,
        cs_count = CoroutineStack:count(),
        pool_count = MainCoroutinePool:count(),
        block_pool_count = BlockCoroutinPool:count(),
        errors = #M.errors,
    }
end

--- 清空协程栈/池/循环钩子/统计（测试夹具；不重置 cc 调度器，需要请另行 _PC_CC.clear()）
function M.reset()
    if CoroutineStack.clear then CoroutineStack:clear() end
    for _, p in ipairs({ MainCoroutinePool, BlockCoroutinPool }) do
        if rawget(p, "_list") ~= nil then p._list = {} end
        if rawget(p, "_removeList") ~= nil then p._removeList = {} end
    end
    M.frame = 0
    M.clock = 0
    M.block_frames = 0
    M.logic_frames = 0
    M.logic_loop = nil
    M.render_loop = nil
    M.errors = {}
    local G = rawget(_G, "Game")
    if type(G) == "table" then
        G.__logicLoop = nil
        G.__renderLoop = nil
    end
end

return true
