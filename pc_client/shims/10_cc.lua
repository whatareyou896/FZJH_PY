--[[
10_cc.lua —— cocos2d-x 无头 shim（owner: core，CORE-02）

目标：让原版 Lua 逻辑/界面定义在**没有引擎**的 Lua 5.1 里可以加载与创建对象：
  1. 真实 tick 的调度器：cc.Director:getScheduler():scheduleScriptFunc /
     performWithDelay / node:onUpdate / node:scheduleUpdateWithPriorityLua / scheduleOnce ...
     —— 由 core/cc_runtime.py 的 CCRuntime.tick(dt) 或 Lua 侧 cc._rt.tick(dt) 驱动
  2. 哑对象树：cc.Node / Layer / Scene / Sprite / Label / Menu... / ccui.*
     —— addChild/removeChild/getChildren 真实维护树；其余方法 no-op 链式返回 self；不渲染
  3. 常量：cc.p/size/rect 及 p* 运算、c3b/c4b、对齐/按键/事件枚举 真实值
  4. 静默开关：`cc._rt.silent`（默认 true）。节点注册监听(registerScriptHandler /
     addTouchEventListener / addClickEventListener) 时不抛错、统一记账到 cc._rt.listeners，
     供 UI 层(CORE/ui_bridge)与测试断言读取；未知 cc 符号自动生成缓存 stub，避免 nil 报错。
  5. cc.UserDefault：内存实现（CORE-01 的 40_storage.lua 在真实模式下会覆盖为落盘实现）
     cc.FileUtils：内存虚拟文件系统 + 只读磁盘回退（同样会被 40_storage.lua 覆盖）

依赖：00_env.lua。其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。

Lua 侧控制面（全局 `_PC_CC`，同时挂在 `cc._rt`）：
  _PC_CC.tick(dt) / .clock / .frame / .silent / .listeners / .node_count / .tasks
  _PC_CC.schedule(fn, interval, repeat_n, delay, kind, target)
  _PC_CC.unschedule(handle) / .clear() / .stats()
]]

local M = {}
_PC_CC = M

M.clock = 0
M.frame = 0
M.silent = true
M.listeners = {}
M.node_count = 0
M.tasks = {}
M.seq = 0
M.quit = false
M.VIEW = { width = 1080, height = 1920 }

function M.clear()
    M.tasks = {}
    M.listeners = {}
    M.seq = 0
    M.clock = 0
    M.frame = 0
end

-- ============================================================ 调度器（真实 tick）
-- task = { fn, kind, target, interval, first, acc, fired, max_fires, paused, key }
--   kind = 'script'   -> fn(dt)                 （cc.Scheduler:scheduleScriptFunc / 全局定时器）
--        = 'update'   -> fn(target, dt)         （node:onUpdate 统一走这一种，内部再调 fn(dt)）
--        = 'once'     -> fn()                   （performWithDelay / scheduleOnce）
--        = 'node'     -> fn(dt, target)         （node:scheduleUpdateWithPriorityLua 等）
-- lupa 注入的 Python 可调用对象在 Lua 里是 userdata，同样视为可调用
local function is_callable(f)
    local t = type(f)
    return t == "function" or t == "userdata"
end
M.is_callable = is_callable

function M.schedule(fn, interval, repeat_n, delay, kind, target, key)
    if not is_callable(fn) then return nil end
    M.seq = M.seq + 1
    local h = M.seq
    local max_fires = nil
    if repeat_n ~= nil and repeat_n >= 0 then
        max_fires = repeat_n + 1
    end
    local iv = tonumber(interval) or 0
    local first = tonumber(delay) or 0
    -- cocos 语义：delay>0 时延迟 delay 后首触发；delay==0 时等一个 interval 再首触发（interval==0 则每帧）
    if first <= 0 then first = iv end
    M.tasks[h] = {
        id = h, fn = fn, kind = kind or "script", target = target, key = key,
        interval = iv, first = first,
        acc = 0, fired = 0, max_fires = max_fires, paused = false,
    }
    return h
end

function M.unschedule(handle)
    if handle ~= nil then M.tasks[handle] = nil end
end

local function fire(task, dt)
    local kind = task.kind
    if kind == "update" then
        task.fn(task.target, dt)
    elseif kind == "node" then
        task.fn(dt, task.target)
    elseif kind == "script" then
        task.fn(dt)
    else -- once
        task.fn()
    end
end

-- 推进 dt 秒；返回本 tick 触发次数
function M.tick(dt)
    dt = tonumber(dt) or (1 / 60)
    M.clock = M.clock + dt
    M.frame = M.frame + 1
    local ids = {}
    for id in pairs(M.tasks) do ids[#ids + 1] = id end
    table.sort(ids)
    local fired = 0
    for _, id in ipairs(ids) do
        local t = M.tasks[id]
        if t and not t.paused then
            t.acc = t.acc + dt
            -- 到点（首个等待 = first，其后间隔 = interval；interval==0 表示每帧）
            if t.acc + 1e-12 >= t.first then
                t.acc = t.acc - t.first
                t.first = t.interval
                t.fired = t.fired + 1
                fire(t, dt)
                fired = fired + 1
                if t.max_fires and t.fired >= t.max_fires then
                    M.tasks[id] = nil
                end
            end
        end
    end
    return fired
end

function M.pending()
    local n = 0
    for _ in pairs(M.tasks) do n = n + 1 end
    return n
end

function M.stats()
    return {
        clock = M.clock, frame = M.frame, silent = M.silent,
        nodes = M.node_count, tasks = M.pending(), listeners = #M.listeners,
    }
end

-- ============================================================ 监听记账（静默开关）
function M.add_listener(node, event, fn)
    local rec = {
        node = (type(node) == "table" and rawget(node, "__cname")) or tostring(node),
        node_id = (type(node) == "table" and rawget(node, "_uid")) or 0,
        event = tostring(event or "handler"),
        has_fn = type(fn) == "function",
        silent = M.silent,
    }
    M.listeners[#M.listeners + 1] = rec
    return rec
end

-- ============================================================ 数学/颜色辅助
local function is_point(v)
    return type(v) == "table" and (v.x ~= nil or v.width ~= nil)
end

cc = cc or {}
cc.exports = cc.exports or _G
cc.exports = cc.exports or _G

local function pt(x, y) return { x = tonumber(x) or 0, y = tonumber(y) or 0 } end

cc.p = function(x, y) return { x = tonumber(x) or 0, y = tonumber(y) or 0 } end
cc.size = function(w, h)
    if type(w) == "table" then return { width = tonumber(w.width or w[1]) or 0, height = tonumber(w.height or w[2]) or 0 } end
    return { width = tonumber(w) or 0, height = tonumber(h) or 0 }
end
cc.rect = function(x, y, w, h) return { x = tonumber(x) or 0, y = tonumber(y) or 0, width = tonumber(w) or 0, height = tonumber(h) or 0 } end
cc.pAdd = function(a, b) return { x = (a.x or 0) + (b.x or 0), y = (a.y or 0) + (b.y or 0) } end
cc.pSub = function(a, b) return { x = (a.x or 0) - (b.x or 0), y = (a.y or 0) - (b.y or 0) } end
cc.pMul = function(a, b)
    if type(b) == "number" then return { x = (a.x or 0) * b, y = (a.y or 0) * b } end
    return { x = (a.x or 0) * (b.x or 0), y = (a.y or 0) * (b.y or 0) }
end
cc.pDot = function(a, b) return (a.x or 0) * (b.x or 0) + (a.y or 0) * (b.y or 0) end
cc.pGetLength = function(a) return math.sqrt((a.x or 0) ^ 2 + (a.y or 0) ^ 2) end
cc.pDistance = function(a, b) return math.sqrt(((a.x or 0) - (b.x or 0)) ^ 2 + ((a.y or 0) - (b.y or 0)) ^ 2) end
cc.pGetDistance = cc.pDistance
cc.pNormalize = function(a)
    local l = math.sqrt((a.x or 0) ^ 2 + (a.y or 0) ^ 2)
    if l == 0 then return { x = 0, y = 0 } end
    return { x = a.x / l, y = a.y / l }
end
cc.pMidpoint = function(a, b) return { x = ((a.x or 0) + (b.x or 0)) / 2, y = ((a.y or 0) + (b.y or 0)) / 2 } end
cc.pLerp = function(a, b, t) return { x = (a.x or 0) + ((b.x or 0) - (a.x or 0)) * t, y = (a.y or 0) + ((b.y or 0) - (a.y or 0)) * t } end
cc.pClamp = function(a, min, max) return { x = math.min(math.max(a.x or 0, min.x or 0), max.x or 0), y = math.min(math.max(a.y or 0, min.y or 0), max.y or 0) } end
cc.pEquals = function(a, b) return (a.x or 0) == (b.x or 0) and (a.y or 0) == (b.y or 0) end
cc.pointEqualToPoint = cc.pEquals
cc.pNeg = function(a) return { x = -(a.x or 0), y = -(a.y or 0) } end
cc.pPerp = function(a) return { x = -(a.y or 0), y = a.x or 0 } end
cc.pRotate = function(a, b) return { x = (a.x or 0) * (b.x or 0) - (a.y or 0) * (b.y or 0), y = (a.x or 0) * (b.y or 0) + (a.y or 0) * (b.x or 0) } end
cc.pUnrotate = function(a, b) return { x = (a.x or 0) * (b.x or 0) + (a.y or 0) * (b.y or 0), y = -(a.x or 0) * (b.y or 0) + (a.y or 0) * (b.x or 0) } end
cc.pAngle = function(a) return math.atan2(a.y or 0, a.x or 0) end
cc.pToAngle = cc.pAngle
cc.pAngleSigned = function(a, b) return math.atan2((a.x or 0) * (b.y or 0) - (a.y or 0) * (b.x or 0), (a.x or 0) * (b.x or 0) + (a.y or 0) * (b.y or 0)) end
cc.pCross = function(a, b) return (a.x or 0) * (b.y or 0) - (a.y or 0) * (b.x or 0) end
cc.pFuzzyEquals = function(a, b, var) local d = var or 0; return math.abs((a.x or 0) - (b.x or 0)) <= d and math.abs((a.y or 0) - (b.y or 0)) <= d end
cc.pZero = { x = 0, y = 0 }
cc.pointEqualToPoint = cc.pEquals

cc.c3b = function(r, g, b) return { r = r or 0, g = g or 0, b = b or 0, a = 255 } end
cc.c4b = function(r, g, b, a) return { r = r or 0, g = g or 0, b = b or 0, a = a or 255 } end
cc.c3f = function(r, g, b) return { r = r or 0, g = g or 0, b = b or 0, a = 1 } end
cc.c4f = function(r, g, b, a) return { r = r or 0, g = g or 0, b = b or 0, a = a or 1 } end
cc.color = function(r, g, b, a) return { r = r or 0, g = g or 0, b = b or 0, a = a or 255 } end
cc.convertColor = function(c, t) return c end
cc.WHITE = cc.c3b(255, 255, 255)
cc.BLACK = cc.c3b(0, 0, 0)
cc.RED = cc.c3b(255, 0, 0)
cc.GREEN = cc.c3b(0, 255, 0)
cc.BLUE = cc.c3b(0, 0, 255)
cc.YELLOW = cc.c3b(255, 255, 0)
cc.ORANGE = cc.c3b(255, 127, 0)
cc.GRAY = cc.c3b(166, 166, 166)

cc.sizeEqualToSize = function(a, b) return (a.width or 0) == (b.width or 0) and (a.height or 0) == (b.height or 0) end
cc.rectEqualToRect = function(a, b)
    return (a.x or 0) == (b.x or 0) and (a.y or 0) == (b.y or 0) and (a.width or 0) == (b.width or 0) and (a.height or 0) == (b.height or 0)
end
cc.rectGetMinX = function(r) return r.x or 0 end
cc.rectGetMinY = function(r) return r.y or 0 end
cc.rectGetMaxX = function(r) return (r.x or 0) + (r.width or 0) end
cc.rectGetMaxY = function(r) return (r.y or 0) + (r.height or 0) end
cc.rectGetMidX = function(r) return (r.x or 0) + (r.width or 0) / 2 end
cc.rectGetMidY = function(r) return (r.y or 0) + (r.height or 0) / 2 end
cc.rectGetWidth = function(r) return r.width or 0 end
cc.rectGetHeight = function(r) return r.height or 0 end
cc.rectContainsPoint = function(r, p)
    return (p.x or 0) >= (r.x or 0) and (p.x or 0) <= (r.x or 0) + (r.width or 0)
        and (p.y or 0) >= (r.y or 0) and (p.y or 0) <= (r.y or 0) + (r.height or 0)
end
cc.rectIntersectsRect = function(a, b)
    return not ((a.x or 0) + (a.width or 0) < (b.x or 0) or (b.x or 0) + (b.width or 0) < (a.x or 0)
        or (a.y or 0) + (a.height or 0) < (b.y or 0) or (b.y or 0) + (b.height or 0) < (a.y or 0))
end
cc.rectUnion = function(a, b)
    local x = math.min(a.x or 0, b.x or 0)
    local y = math.min(a.y or 0, b.y or 0)
    local mx = math.max((a.x or 0) + (a.width or 0), (b.x or 0) + (b.width or 0))
    local my = math.max((a.y or 0) + (a.height or 0), (b.y or 0) + (b.height or 0))
    return { x = x, y = y, width = mx - x, height = my - y }
end

-- ============================================================ 枚举常量（稳定值，可比较）
cc.TEXT_ALIGNMENT_LEFT = 0
cc.TEXT_ALIGNMENT_CENTER = 1
cc.TEXT_ALIGNMENT_RIGHT = 2
cc.TEXT_ALIGNMENT_TOP = 0
cc.TEXT_ALIGNMENT_BOTTOM = 2
cc.VERTICAL_TEXT_ALIGNMENT_TOP = 0
cc.VERTICAL_TEXT_ALIGNMENT_CENTER = 1
cc.VERTICAL_TEXT_ALIGNMENT_BOTTOM = 2
cc.TEXT_ALIGNMENT_MASK = 0
cc.Alignment = { LEFT = 0, CENTER = 1, RIGHT = 2, TOP = 0, BOTTOM = 2 }
cc.ResolutionPolicy = {
    EXACT_FIT = 0, NO_BORDER = 1, SHOW_ALL = 2, FIXED_HEIGHT = 3, FIXED_WIDTH = 4, UNKNOWN = 5,
}
cc.HorizontalAlignment = { LEFT = 0, CENTER = 1, RIGHT = 2 }
cc.VerticalAlignment = { TOP = 0, CENTER = 1, BOTTOM = 2 }

cc.KeyCode = cc.KeyCode or {}
do
    local kc = cc.KeyCode
    for i, ch in ipairs({ "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
        "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z" }) do
        kc["KEY_" .. ch] = 64 + i
    end
    for i = 0, 9 do kc["KEY_" .. tostring(i)] = 20 + i end
    local others = {
        KEY_SPACE = 44, KEY_ENTER = 66, KEY_TAB = 61, KEY_BACKSPACE = 67, KEY_ESCAPE = 111,
        KEY_LEFT = 81, KEY_RIGHT = 83, KEY_UP = 82, KEY_DOWN = 84,
        KEY_SHIFT = 59, KEY_CTRL = 113, KEY_ALT = 57, KEY_CAPSLOCK = 115,
        KEY_DELETE = 112, KEY_HOME = 74, KEY_END = 77, KEY_PGUP = 75, KEY_PGDOWN = 78,
        KEY_F1 = 131, KEY_F2 = 132, KEY_F3 = 133, KEY_F4 = 134,
    }
    for k, v in pairs(others) do kc[k] = v end
end
cc.KEY = cc.KEY or cc.KeyCode
cc.Handler = cc.Handler or {
    EVENT_TOUCH_BEGAN = 1, EVENT_TOUCH_MOVED = 2, EVENT_TOUCH_ENDED = 3, EVENT_TOUCH_CANCELLED = 4,
    EVENT_KEYBOARD_PRESSED = 5, EVENT_KEYBOARD_RELEASED = 6,
    EVENT_SENDER_TOUCH_BEGAN = 7, EVENT_SENDER_TOUCH_MOVED = 8, EVENT_SENDER_TOUCH_ENDED = 9,
    EVENT_SENDER_TOUCH_CANCELLED = 10,
}
cc.PACKAGE_NAME = cc.PACKAGE_NAME or "cocos"
cc.FRAME_SIZE = 60
cc.DIRECTOR_PROJECTION_2D = 0
cc.DIRECTOR_PROJECTION_3D = 1
cc.TOUCH_ONE_BY_ONE = 1
cc.TOUCH_ALL_AT_ONCE = 2
cc.TOUCH_EVENT_BEGAN = 1
cc.TOUCH_EVENT_MOVED = 2
cc.TOUCH_EVENT_ENDED = 3
cc.TOUCH_EVENT_CANCELED = 4
cc.CONTROL_EVENTTYPE_TOUCH_DOWN = 1
cc.CONTROL_EVENTTYPE_TOUCH_DRAG_INSIDE = 2
cc.CONTROL_EVENTTYPE_TOUCH_DRAG_OUTSIDE = 3
cc.CONTROL_EVENTTYPE_TOUCH_DRAG_ENTER = 4
cc.CONTROL_EVENTTYPE_TOUCH_DRAG_EXIT = 5
cc.CONTROL_EVENTTYPE_TOUCH_UP_INSIDE = 6
cc.CONTROL_EVENTTYPE_TOUCH_UP_OUTSIDE = 7
cc.CONTROL_EVENTTYPE_TOUCH_CANCEL = 8
cc.CONTROL_EVENTTYPE_VALUE_CHANGED = 9
cc.TransitionType = { PROGRESS_LEFT = 0, PROGRESS_RIGHT = 1 }
cc.HORIZONTAL = 0
cc.VERTICAL = 1
cc.FLIPED = 2

-- ============================================================ 哑对象树
local NODE_MT = {}
local NodeClass
local CLASSES = {}
local generic_method

local function class_lookup(cls, k)
    local c = cls
    while c do
        local v = rawget(c, k)
        if v ~= nil then return v end
        c = rawget(c, "__super")
    end
    return nil
end

NODE_MT.__index = function(t, k)
    local cls = rawget(t, "__class")
    if cls then
        local v = class_lookup(cls, k)
        if v ~= nil then return v end
    end
    return generic_method
end

local function new_node(name)
    local cls = CLASSES[name] or NodeClass
    M.node_count = M.node_count + 1
    local o = setmetatable({
        __class = cls, __cname = name, _uid = M.node_count,
        _tag = -1, _pos = { x = 0, y = 0 }, _size = { width = 0, height = 0 },
        _scaleX = 1, _scaleY = 1, _anchor = { x = 0.5, y = 0.5 },
        _visible = true, _opacity = 255, _zorder = 0, _rotation = 0, _name = "",
    }, NODE_MT)
    return o
end

generic_method = function(self, ...)
    return self
end

-- 通用方法（挂在 NodeClass 上，所有子类经 __super 继承）
NodeClass = { __cname = "cc.Node", __is_cc_class = true }
local N = NodeClass

function N:addChild(child, z, tag)
    if type(child) ~= "table" then return child end
    if rawget(child, "_parent") == self then return child end
    local list = rawget(self, "_children")
    if not list then list = {}; rawset(self, "_children", list) end
    rawset(child, "_parent", self)
    if z ~= nil then rawset(child, "_zorder", tonumber(z) or 0) end
    if tag ~= nil then rawset(child, "_tag", tag); local tags = rawget(self, "_tags") or {}; rawset(self, "_tags", tags); tags[tag] = child end
    list[#list + 1] = child
    if not M.silent and type(M.on_add_child) == "function" then M.on_add_child(self, child) end
    return child
end
function N:removeChild(child, cleanup)
    local list = rawget(self, "_children")
    if list then
        for i = #list, 1, -1 do
            if list[i] == child then table.remove(list, i) end
        end
    end
    if type(child) == "table" then rawset(child, "_parent", nil) end
end
function N:removeFromParentAndCleanup(cleanup)
    local p = rawget(self, "_parent")
    if p then p:removeChild(self, cleanup) end
    rawset(self, "_parent", nil)
end
function N:removeFromParent() return self:removeFromParentAndCleanup(true) end
function N:removeAllChildren() rawset(self, "_children", {}) end
function N:getChildren() return rawget(self, "_children") or {} end
function N:getChildrenCount() return #(rawget(self, "_children") or {}) end
function N:getChildByTag(tag)
    local tags = rawget(self, "_tags")
    if tags and tags[tag] ~= nil then return tags[tag] end
    for _, c in ipairs(rawget(self, "_children") or {}) do
        if rawget(c, "_tag") == tag then return c end
    end
    return nil
end
function N:getChildByName(name)
    for _, c in ipairs(rawget(self, "_children") or {}) do
        if rawget(c, "_name") == name then return c end
    end
    return nil
end
function N:getParent() return rawget(self, "_parent") end
function N:setParent(p) rawset(self, "_parent", p) end
function N:setTag(tag) rawset(self, "_tag", tag) end
function N:getTag() return rawget(self, "_tag") or -1 end
function N:setName(name) rawset(self, "_name", name) end
function N:getName() return rawget(self, "_name") or "" end
function N:setLocalZOrder(z) rawset(self, "_zorder", tonumber(z) or 0) end
function N:setZOrder(z) rawset(self, "_zorder", tonumber(z) or 0) end
function N:getLocalZOrder() return rawget(self, "_zorder") or 0 end
function N:setPosition(x, y)
    local p = rawget(self, "_pos")
    if type(x) == "table" then p.x, p.y = tonumber(x.x) or 0, tonumber(x.y) or 0
    else p.x, p.y = tonumber(x) or 0, tonumber(y) or p.y end
end
function N:setPositionX(x) rawget(self, "_pos").x = tonumber(x) or 0 end
function N:setPositionY(y) rawget(self, "_pos").y = tonumber(y) or 0 end
function N:getPosition()
    local p = rawget(self, "_pos"); return { x = p.x, y = p.y }
end
function N:getPositionX() return rawget(self, "_pos").x end
function N:getPositionY() return rawget(self, "_pos").y end
function N:setContentSize(w, h)
    local s = rawget(self, "_size")
    if type(w) == "table" then s.width, s.height = tonumber(w.width) or 0, tonumber(w.height) or 0
    else s.width, s.height = tonumber(w) or 0, tonumber(h) or 0 end
end
function N:getContentSize()
    local s = rawget(self, "_size"); return { width = s.width, height = s.height }
end
function N:setAnchorPoint(x, y)
    local a = rawget(self, "_anchor")
    if type(x) == "table" then a.x, a.y = tonumber(x.x) or 0, tonumber(x.y) or 0
    else a.x, a.y = tonumber(x) or 0, tonumber(y) or 0 end
end
function N:getAnchorPoint() local a = rawget(self, "_anchor"); return { x = a.x, y = a.y } end
function N:setScale(s)
    if type(s) == "table" then rawset(self, "_scaleX", s.x or 1); rawset(self, "_scaleY", s.y or s.x or 1)
    else rawset(self, "_scaleX", s or 1); rawset(self, "_scaleY", s or 1) end
end
function N:setScaleX(s) rawset(self, "_scaleX", s or 1) end
function N:setScaleY(s) rawset(self, "_scaleY", s or 1) end
function N:getScale() return rawget(self, "_scaleX") or 1 end
function N:getScaleX() return rawget(self, "_scaleX") or 1 end
function N:getScaleY() return rawget(self, "_scaleY") or 1 end
function N:setVisible(v) rawset(self, "_visible", v and true or false) end
function N:isVisible() return rawget(self, "_visible") ~= false end
function N:setOpacity(o) rawset(self, "_opacity", o or 255) end
function N:getOpacity() return rawget(self, "_opacity") or 255 end
function N:setRotation(r) rawset(self, "_rotation", r or 0) end
function N:getRotation() return rawget(self, "_rotation") or 0 end
function N:setColor(c) rawset(self, "_color", c) end
function N:getColor() return rawget(self, "_color") or cc.WHITE end
function N:retain() return self end
function N:release() return self end
function N:autorelease() return self end
function N:cleanup() return self end
function N:ignoreAnchorPointForPosition(v) return self end
function N:setCascadeOpacityEnabled(v) return self end
function N:setCascadeColorEnabled(v) return self end
function N:setOpacityModifyRGB(v) return self end
function N:setFlipX(v) rawset(self, "_flipX", v); return self end
function N:setFlipY(v) rawset(self, "_flipY", v); return self end
function N:getBoundingBox()
    local s = rawget(self, "_size")
    return cc.rect(0, 0, s.width, s.height)
end
function N:convertToNodeSpace(p) return p end
function N:convertToWorldSpace(p) return p end
function N:convertToNodeSpaceAR(p) return p end
function N:convertToWorldSpaceAR(p) return p end
function N:setUserObject(o) rawset(self, "_userobj", o) end
function N:getUserObject() return rawget(self, "_userobj") end
function N:onEnter() rawset(self, "_in_tree", true) end
function N:onExit() rawset(self, "_in_tree", false) end
function N:isRunning() return rawget(self, "_in_tree") == true end
function N:getScene()
    local p = self
    while rawget(p, "_parent") do p = rawget(p, "_parent") end
    return p
end

-- ---- 动作（哑：记录在 _running 上，不驱动）----
function N:runAction(action, tag)
    rawset(self, "_running", action)
    if tag then rawset(self, "_running_tag", tag) end
    return action
end
function N:stopAction(action) rawset(self, "_running", nil) end
function N:stopActionByTag(tag) rawset(self, "_running", nil) end
function N:stopAllActions() rawset(self, "_running", nil) end
function N:getActionByTag(tag) return rawget(self, "_running") end
function N:getNumberOfRunningActions() return rawget(self, "_running") and 1 or 0 end

-- ---- 调度（真实 tick；签名见文件头）----
function N:onUpdate(fn)
    if rawget(self, "_update_handle") then M.unschedule(rawget(self, "_update_handle")) end
    if not is_callable(fn) then return end
    local h = M.schedule(function(t, dt) fn(dt) end, 0, -1, 0, "update", self)
    rawset(self, "_update_handle", h)
end
function N:scheduleUpdateWithPriorityLua(fn, priority)
    if rawget(self, "_update_handle") then M.unschedule(rawget(self, "_update_handle")) end
    if not is_callable(fn) then return end
    local h = M.schedule(fn, 0, -1, 0, "node", self)
    rawset(self, "_update_handle", h)
end
function N:unscheduleUpdate()
    if rawget(self, "_update_handle") then M.unschedule(rawget(self, "_update_handle")); rawset(self, "_update_handle", nil) end
end
function N:scheduleOnce(fn, delay, key)
    return M.schedule(fn, 0, 0, tonumber(delay) or 0, "once", self, key)
end
function N:schedule(callback, interval, repeat_n, delay, key)
    -- 注意：游戏里 app.extends.NodeEx 会用同名方法覆盖它；这里保留 cocos 原生签名兜底
    if type(callback) ~= "function" then return nil end
    local h = M.schedule(function(dt) callback(dt) end, tonumber(interval) or 0, repeat_n == nil and -1 or repeat_n, tonumber(delay) or 0, "node", self, key)
    rawset(self, "_sched_" .. tostring(key or h), h)
    return h
end
function N:unschedule(key_or_fn)
    if type(key_or_fn) == "string" or type(key_or_fn) == "number" then
        local h = rawget(self, "_sched_" .. tostring(key_or_fn))
        if h then M.unschedule(h) end
    end
end
function N:unscheduleAllCallbacks()
    local keys = {}
    for k in pairs(self) do if type(k) == "string" and k:find("^_sched_") then keys[#keys + 1] = k end end
    for _, k in ipairs(keys) do M.unschedule(rawget(self, k)); rawset(self, k, nil) end
    self:unscheduleUpdate()
end
N.unscheduleAllSelectors = N.unscheduleAllCallbacks
function N:delayFunc(delay, fn) return M.schedule(fn, 0, 0, tonumber(delay) or 0, "once", self) end
function N:uniqueDelayFunc(key, delay, fn) return self:delayFunc(delay, fn) end

-- ---- 事件/触摸监听（静默记账）----
function N:registerScriptHandler(fn, handler)
    rawset(self, "_script_handler", fn)
    M.add_listener(self, handler or "scriptHandler", fn)
    return self
end
function N:unregisterScriptHandler() rawset(self, "_script_handler", nil) return self end
function N:registerScriptKeypadHandler(fn, handler)
    rawset(self, "_keypad_handler", fn); M.add_listener(self, "keypadHandler", fn); return self
end
function N:unregisterScriptKeypadHandler() rawset(self, "_keypad_handler", nil) return self end
function N:addTouchEventListener(fn)
    rawset(self, "_touch_handler", fn); M.add_listener(self, "touch", fn); return self
end
function N:addClickEventListener(fn)
    rawset(self, "_click_handler", fn); M.add_listener(self, "click", fn); return self
end
function N:setTouchEnabled(v) rawset(self, "_touch_enabled", v and true or false); return self end
function N:isTouchEnabled() return rawget(self, "_touch_enabled") == true end
function N:setTouchSwallowEnabled(v) return self end
function N:setSwallowTouches(v) return self end
function N:setTouchMode(v) return self end
function N:addEventListener(fn, target) M.add_listener(self, "event", fn); return self end

-- setter 统一链式返回 self（cocos 原生 setter 返回 void；游戏代码里存在 :setXxx():setYyy() 链式写法）
do
    local chain_setters = {
        "setPosition", "setPositionX", "setPositionY", "setContentSize", "setAnchorPoint",
        "setScale", "setScaleX", "setScaleY", "setVisible", "setOpacity", "setRotation",
        "setColor", "setTag", "setName", "setLocalZOrder", "setZOrder", "setParent",
        "setUserObject", "setFlipX", "setFlipY", "setCascadeOpacityEnabled",
        "setCascadeColorEnabled", "setOpacityModifyRGB", "ignoreAnchorPointForPosition",
        "setTouchEnabled", "setTouchSwallowEnabled", "setSwallowTouches", "setTouchMode",
        "setTouchEnabled", "onEnter", "onExit", "cleanup",
    }
    for _, name in ipairs(chain_setters) do
        local f = NodeClass[name]
        if f then
            NodeClass[name] = function(self, ...)
                f(self, ...)
                return self
            end
        end
    end
end

NodeClass.create = function(self, ...) return new_node(rawget(self, "__cname") or "cc.Node") end
NodeClass.new = NodeClass.create

CLASSES["cc.Node"] = NodeClass

local function get_class(name, super)
    local c = CLASSES[name]
    if c then return c end
    c = { __cname = name, __super = super or NodeClass, __is_cc_class = true }
    c.create = function(self, ...) return new_node(name) end
    c.new = c.create
    setmetatable(c, {
        __index = function(t, k)
            -- 未知静态方法（如 createWithSpriteFrameName）：返回能造对象的函数
            return function(self, ...) return new_node(name) end
        end,
        __call = function(t, ...) return new_node(name) end,
    })
    CLASSES[name] = c
    return c
end

cc.Node = NodeClass
-- 命名空间先建好（未知成员由各自的 metatable 懒生成 stub 类）
ccui = ccui or {}
ccexp = ccexp or {}
cc.ccui = ccui
cc.ccexp = ccexp

local node_classes = {
    "cc.Layer", "cc.LayerColor", "cc.LayerGradient", "cc.LayerMultiplex", "cc.Scene", "cc.Sprite",
    "cc.Label", "cc.LabelTTF", "cc.LabelAtlas", "cc.LabelBMFont", "cc.RichText", "cc.Menu",
    "cc.MenuItem", "cc.MenuItemSprite", "cc.MenuItemImage", "cc.MenuItemLabel", "cc.MenuItemToggle",
    "cc.DrawNode", "cc.RenderTexture", "cc.ParticleSystem", "cc.ParticleSystemQuad", "cc.ProgressTimer",
    "cc.EditBox", "cc.TableView", "cc.TableViewCell", "cc.ScrollView", "cc.Animation", "cc.Skeleton",
    "ccui.Widget", "ccui.Layout", "ccui.RelativeBox", "ccui.HBox", "ccui.VBox", "ccui.ImageView",
    "ccui.Button", "ccui.Text", "ccui.TextAtlas", "ccui.TextBMFont", "ccui.TextField",
    "ccui.LoadingBar", "ccui.Slider", "ccui.CheckBox", "ccui.ListView", "ccui.PageView",
    "ccui.ScrollView", "ccui.RichText", "ccui.RichElementText", "ccui.RichElementImage",
    "ccui.TabControl", "ccui.LayoutComponent", "ccui.Helper",
}
for _, cn in ipairs(node_classes) do
    local root, rest = cc, cn
    if cn:sub(1, 5) == "ccui." then root, rest = ccui, cn:sub(6)
    elseif cn:sub(1, 7) == "ccexp." then root, rest = ccexp, cn:sub(8)
    elseif cn:sub(1, 3) == "cc." then rest = cn:sub(4) end
    local parts = {}
    for w in string.gmatch(rest, "[^%.]+") do parts[#parts + 1] = w end
    local cur = root
    for i = 1, #parts - 1 do
        cur[parts[i]] = cur[parts[i]] or {}
        cur = cur[parts[i]]
    end
    cur[parts[#parts]] = get_class(cn)
end

-- ccui / ccexp 的未知成员：懒生成 stub 类并缓存（ccui.NewWidget:create() 可用）
local function ns_mt(nsname)
    return {
        __index = function(t, k)
            local v = get_class(nsname .. "." .. tostring(k))
            rawset(t, k, v)
            return v
        end,
    }
end
setmetatable(ccui, ns_mt("ccui"))
setmetatable(ccexp, ns_mt("ccexp"))

-- ============================================================ 动作/对象哑类（自动 stub）
local function make_stub(name)
    -- 动作/参数类对象：table 可被 :create(...) / 调用，实例方法一律返回 self
    local c = { __cname = name, __is_cc_class = true }
    c.create = function(self, ...) return new_node(name) end
    c.new = c.create
    setmetatable(c, {
        __index = function(t, k) return function(self, ...) return new_node(name) end end,
        __call = function(t, ...) return new_node(name) end,
    })
    return c
end

-- ============================================================ cc.Director / Scheduler
local scheduler = {}
function scheduler:scheduleScriptFunc(fn, interval, paused)
    if not is_callable(fn) then return nil end
    local h = M.schedule(fn, tonumber(interval) or 0, -1, 0, "script", nil)
    if paused then M.tasks[h].paused = true end
    return h
end
function scheduler:unscheduleScriptEntry(handle) M.unschedule(handle) end
function scheduler:scheduleUpdate(fn) return self:scheduleScriptFunc(fn, 0, false) end
function scheduler:setTimeScale(v) M.time_scale = v end
function scheduler:getTimeScale() return M.time_scale or 1 end

local dispatcher = new_node("cc.EventDispatcher")

local director = {}
function director:getInstance() return self end
function director:getScheduler() return scheduler end
function director:getActionManager() return make_stub("cc.ActionManager"):create() end
function director:getEventDispatcher() return dispatcher end
function director:getRunningScene()
    if not M.scene then M.scene = new_node("cc.Scene") end
    return M.scene
end
function director:replaceScene(scene) M.scene = scene end
function director:runWithScene(scene) M.scene = scene; if type(scene) == "table" then scene:onEnter() end end
function director:pushScene(scene) M.scene = scene end
function director:popScene() return M.scene end
function director:getWinSize() return { width = M.VIEW.width, height = M.VIEW.height } end
function director:getWinSizeInPixels() return self:getWinSize() end
function director:getVisibleSize() return self:getWinSize() end
function director:getVisibleOrigin() return { x = 0, y = 0 } end
function director:getFrameSize() return self:getWinSize() end
function director:setAnimationInterval(v) M.interval = tonumber(v) or (1 / 60) end
function director:getAnimationInterval() return M.interval or (1 / 60) end
function director:setDisplayStats(v) end
function director:setContentScaleFactor(v) M.scale_factor = v end
function director:getContentScaleFactor() return M.scale_factor or 1 end
function director:getFrameRate() return 60 end
function director:getTotalFrames() return M.frame end
function director:getSchedulerTimeScale() return 1 end
function director:pause() M.paused = true end
function director:resume() M.paused = false end
function director:startAnimation() M.paused = false end
function director:stopAnimation() M.paused = true end
function director:getOpenGLView() return M.glview end
function director:getTextureCache() return M.texture_cache end
function director:getNotificationNode() return nil end
function director:setNotificationNode(n) return n end
function director:purgeCachedData() end
function director:endToLua()
    M.quit = true
    return 0
end
director.end_ = director.endToLua

M.glview = new_node("cc.GLView")
M.texture_cache = new_node("cc.TextureCache")
cc.Director = director

-- ============================================================ 其他 cc 命名空间/服务对象（哑）
cc.SimpleAudioEngine = cc.SimpleAudioEngine or {}
function cc.SimpleAudioEngine:getInstance() return self end
function cc.SimpleAudioEngine:sharedEngine() return self end
cc.AudioEngine = cc.AudioEngine or {}
function cc.AudioEngine:getInstance() return self end
cc.NotificationCenter = cc.NotificationCenter or {}
function cc.NotificationCenter:getInstance() return self end
cc.SpriteFrameCache = cc.SpriteFrameCache or {}
function cc.SpriteFrameCache:getInstance() return self end
cc.ShaderCache = cc.ShaderCache or {}
function cc.ShaderCache:getInstance() return self end
cc.GLProgramCache = cc.GLProgramCache or {}
function cc.GLProgramCache:getInstance() return self end
cc.AnimationCache = cc.AnimationCache or {}
function cc.AnimationCache:getInstance() return self end
cc.TextureCache = cc.TextureCache or {}
function cc.TextureCache:getInstance() return M.texture_cache end
cc.Pool = cc.Pool or {}
function cc.Pool:getInstance() return self end
function cc.Pool:putInPool(obj) end
function cc.Pool:hasObject(cname) return false end
cc.FontDefinition = cc.FontDefinition or {}
function cc.FontDefinition:create() return new_node("cc.FontDefinition") end
cc.UserDefault = cc.UserDefault or {}
function cc.UserDefault:getInstance() return self end
if not cc.UserDefault.getStringForKey then
    function cc.UserDefault:getStringForKey(key, default)
        if self._store and self._store[key] ~= nil then return self._store[key] end
        return default or ""
    end
    function cc.UserDefault:setStringForKey(key, value)
        self._store = self._store or {}
        self._store[key] = value
        return true
    end
    function cc.UserDefault:deleteValueForKey(key)
        if self._store then self._store[key] = nil end
        return true
    end
    function cc.UserDefault:flush() return true end
end

-- ============================================================ 默认 cc.FileUtils（内存虚拟 FS；40_storage 真实模式会覆盖）
if not cc.FileUtils then
    local FU = {}
    FU.__index = FU
    local inst = setmetatable({ _mem = {} }, FU)
    cc.FileUtils = {
        getInstance = function() return inst end,
    }
    function inst:getWritablePath() return (rawget(_G, "PC_CLIENT_DIR") or ".") .. "/saves/" end
    function inst:createDirectory(path) self._mem["dir:" .. tostring(path)] = true; return true end
    function inst:isFileExist(path)
        local p = tostring(path)
        if self._mem[p] ~= nil then return true end
        local f = io.open(p, "rb"); if f then f:close(); return true end
        return false
    end
    function inst:getStringFromFile(path)
        local p = tostring(path)
        if self._mem[p] ~= nil then return self._mem[p] end
        local f = io.open(p, "rb")
        if not f then return "" end
        local s = f:read("*a"); f:close(); return s or ""
    end
    function inst:writeStringToFile(content, path)
        self._mem[tostring(path)] = tostring(content or ""); return true
    end
    function inst:deleteFile(path) self._mem[tostring(path)] = nil; return true end
    inst.removeFile = inst.deleteFile
end

-- ============================================================ cc 顶层自动 stub（未知符号缓存，保证 nil 安全）
local cc_stub_mt = {
    __index = function(t, k)
        local v
        if type(k) == "string" and (k:match("^[A-Z_0-9]+$") and #k >= 2 and not k:match("^create")) then
            v = k -- 未知全大写常量：返回稳定字符串（可比较、可拼接）
        else
            v = make_stub("cc." .. tostring(k))
        end
        rawset(t, k, v)
        return v
    end,
}
setmetatable(cc, cc_stub_mt)

-- ccui / ccexp / display 等命名空间：同样的自动 stub
local function ensure_ns(name)
    local ns = cc[name]
    if type(ns) ~= "table" then ns = {}; cc[name] = ns end
    if getmetatable(ns) == nil then
        setmetatable(ns, {
            __index = function(t, k)
                local v = get_class(name .. "." .. tostring(k))
                rawset(t, k, v)
                return v
            end,
        })
    end
    return ns
end
cc.display = cc.display or {}
local display = cc.display
_G.display = display
display.CENTER = 1
display.LEFT = 2
display.RIGHT = 3
display.TOP = 4
display.BOTTOM = 5
display.TOP_LEFT = 6
display.TOP_RIGHT = 7
display.BOTTOM_LEFT = 8
display.BOTTOM_RIGHT = 9
display.newScene = function(name) return new_node("cc.Scene") end
display.newLayer = function() return new_node("cc.Layer") end
display.newNode = function() return new_node("cc.Node") end
display.newSprite = function(...) return new_node("cc.Sprite") end
display.newLabel = function(...) return new_node("cc.Label") end
display.newTTFLabel = function(...) return new_node("cc.LabelTTF") end
display.newTTFLabelWithShadow = display.newTTFLabel
display.newTTFLabelWithOutline = display.newTTFLabel
display.newBMFontLabel = function(...) return new_node("cc.LabelBMFont") end
display.newColorLayer = function(...) return new_node("cc.LayerColor") end
display.newProgressTimer = function(...) return new_node("cc.ProgressTimer") end
display.newScale9Sprite = function(...) return new_node("ccui.ImageView") end
display.size = { width = M.VIEW.width, height = M.VIEW.height }
display.width = M.VIEW.width
display.height = M.VIEW.height
display.cx = M.VIEW.width / 2
display.cy = M.VIEW.height / 2
display.left = 0
display.right = M.VIEW.width
display.top = M.VIEW.height
display.bottom = 0
display.center = { x = M.VIEW.width / 2, y = M.VIEW.height / 2 }

-- ccui 常用常量（真实数值）
ccui.TouchEventType = { BEGAN = 0, MOVED = 1, ENDED = 2, CANCELED = 3 }
ccui.TextType = { LEFT = 0, CENTER = 1, RIGHT = 2 }
ccui.LayoutType = { ABSOLUTE = 0, VERTICAL = 1, HORIZONTAL = 2, RELATIVE = 3 }
ccui.ScrollViewDir = { NONE = 0, VERTICAL = 1, HORIZONTAL = 2, BOTH = 3 }
ccui.ScrollviewEventType = { SCROLL_TO_TOP = 0, SCROLL_TO_BOTTOM = 1, SCROLL_TO_LEFT = 2, SCROLL_TO_RIGHT = 3, SCROLLING = 4, BOUNCE_TOP = 5, BOUNCE_BOTTOM = 6, BOUNCE_LEFT = 7, BOUNCE_RIGHT = 8 }
ccui.CheckBoxEventType = { SELECTED = 0, UNSELECTED = 1 }
ccui.SliderEventType = { PERCENT_CHANGED = 0 }
ccui.TextFiledEventType = { ATTACH_WITH_IME = 0, DETACH_WITH_IME = 1, INSERT_TEXT = 2, DELETE_BACKWARD = 3 }
ccui.LoadingBarType = { LEFT = 0, RIGHT = 1 }
ccui.KEYBOARD_RETURNTYPE_DEFAULT = 0
ccui.KEYBOARD_RETURNTYPE_DONE = 1
ccui.KEYBOARD_RETURNTYPE_SEND = 2
ccui.KEYBOARD_RETURNTYPE_SEARCH = 3
ccui.KEYBOARD_RETURNTYPE_GO = 4
ccui.KEYBOARD_INPUT_MODE_ANY = 0
ccui.KEYBOARD_INPUT_MODE_SINGLE_LINE = 1

-- 控制面挂到 cc._rt
cc._rt = M

-- device 全局（cocos2d-x 平台对象；原版 Definition.lua:695 等读 device.platform）
_G.device = _G.device or { platform = "windows", language = "zh" }

-- ============================================================
-- CORE-08 公共缺口（合并 mod_biwu / mod_fight，原探针本地兜底上收）
-- 均在 10_cc 加载阶段注入 package.preload，早于任何业务模块 require。
-- ============================================================

-- [mod_biwu] Resource.lua:397 require("Layer/PartUI/PartUI.lua").create()['root']
--   该 Layer 不在解密资产里；提供 create()['root'] 返回可被 Helper:convertUI 的哑 cc.Node。
do
    local key = "Layer/PartUI/PartUI.lua"
    if package.preload[key] == nil then
        local function create()
            local ok, node = pcall(function()
                return cc.Node:create()
            end)
            local root = (ok and node) or new_node("cc.Node")
            return { root = root }
        end
        package.preload[key] = function()
            return { create = create }
        end
    end
end

-- [mod_fight] AnimResManager 无头桩（原 probes/fight/headless_fight.lua installAnimResStub）
--   原版 initAnimResInfo 依赖 spine38（无头为 nil）直接 return → 动画表全空。
--   这里用 script.newbattle.demo.animRes["动画资源"] 直查建三张索引，表现数据用固定值合成：
--   时长 0.5s / 单条 Hurt 事件 stringValue=HIT_POS.CHEST / 位移 100。伤害/命中仍走数据表。
do
    local key = "app.FightSystem.ResourceManager.AnimResManager"
    if package.preload[key] == nil and package.loaded[key] == nil then
        package.preload[key] = function()
            local animResMap = require("script.newbattle.demo.animRes")["动画资源"]
            local FightCommons = require("app.FightSystem.FightCommons")
            local attack_anim, other_anim, other_weapon_anim = {}, {}, {}
            for _, res in pairs(animResMap) do
                if res.animType == 1 then
                    attack_anim[tostring(res.animResId) .. "|" .. res.weaponModule] = res
                elseif res.animType == 0 then
                    other_anim[tostring(res.animResId)] = res
                elseif res.animType == 2 then
                    other_weapon_anim[tostring(res.animResId) .. "|" .. res.weaponModule] = res
                end
            end
            local DEFAULT_TIME, DEFAULT_OFFSET = 0.5, 100
            local stub = {}
            local function hurtEvent()
                return { name = "Hurt", stringValue = FightCommons.HIT_POS.CHEST,
                         time = 0.25, floatValue = 0, intValue = 0 }
            end
            function stub:getAttackAnimName(animResId, weaponModule)
                local r = attack_anim[tostring(animResId) .. "|" .. weaponModule]
                assert(r, "AnimResStub: attack anim 未找到 " .. tostring(animResId) .. "|" .. tostring(weaponModule))
                return r.anim
            end
            function stub:getOtherAnimName(animResId)
                local r = other_anim[tostring(animResId)]
                assert(r, "AnimResStub: other anim 未找到 " .. tostring(animResId))
                return r.anim
            end
            function stub:getOtherAnimNameByWeapon(animResId, weaponModule)
                local r = other_weapon_anim[tostring(animResId) .. "|" .. weaponModule]
                assert(r, "AnimResStub: other weapon anim 未找到 " .. tostring(animResId))
                return r.anim
            end
            function stub:getAnimTime() return DEFAULT_TIME end
            function stub:getAnimEvents() return { hurtEvent() } end
            function stub:getAnimHurtEvents() return { hurtEvent() } end
            function stub:getAttackAnimOffset() return DEFAULT_OFFSET end
            function stub:getAnimResInfo()
                return { attack_anim = attack_anim, other_anim = other_anim,
                         other_weapon_anim = other_weapon_anim,
                         anim_event_info = {}, anim_time = {}, atk_offset = {} }
            end
            return stub
        end
    end
end

return true
