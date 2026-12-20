--[[
00_env.lua —— 运行环境基础层（owner: core）

内容：
  0. Lua 5.2 运行时垫片：补齐 5.1 专有 API（unpack/loadstring/setfenv/getfenv/module/
     math.mod/table.maxn/table.getn）—— 运行时用 lupa.lua52（原因见下）
  1. 解析目录全局：PC_CLIENT_DIR / PC_SHIMS_DIR / PC_ROOT / PC_ASSETS
  2. 加载 constants.lua（从 Definition.lua 自动提取的 167 个全局常量）
  3. 基础全局函数：MapIsEmpty / clone / tableCover / switch / string.split / table.keys / table.length
  4. 全局常量：PRINT_MODE / ROLE_AGE_LIMIT / DEBUG_MODE
  5. 时间函数：WEB_TIME / GetTime / SetTime / GetLocalTime / Sleep
  6. printTable（调试打印）
  7. 加载原版纯 Lua 工具层：extends/{tableEx,StringEx,MathEx}.lua + cocos/cocos2d/functions.lua

运行时版本（CORE-04 决定）：
  用 lupa 的 **Lua 5.2**（`from lupa import lua52`）而不是 5.1：
    原版协程机制（third/coroutine/CoroutineStack.lua、third/async/AsyncFunction.lua）都在
    xpcall 包裹的函数体里 `coroutine.yield()`；这是真机 LuaJIT 支持的语义，
    标准 Lua 5.1 会报 "attempt to yield across metamethod/C-call boundary"，
    Lua 5.2+ 才支持 yield 跨 pcall/xpcall/metamethod（且 5.2 仍是纯 double 数字模型，
    tostring(1.0)=="1"，不与 5.1 数值表现分叉；5.3+ 的整数/浮点子类型会改变 tostring/格式化，不选用）。
  本文件第 0 节补回 5.1 专有 API，保证原版 5.1 代码照常运行。

依赖：无（只依赖 PC_ASSETS 或脚本自身位置推导）。
其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

-- ===== 0. Lua 5.2 运行时垫片：补 5.1 专有 API =====
if _VERSION ~= "Lua 5.1" then
    unpack = unpack or table.unpack
    loadstring = loadstring or load
    math.mod = math.mod or math.fmod
    if table.maxn == nil then
        function table.maxn(t)
            local m = 0
            for k in pairs(t) do
                if type(k) == "number" and k > m then m = k end
            end
            return m
        end
    end
    if table.getn == nil then
        -- 5.2 移除；之后 30_helper 加载原版 TableProxy 时会换成原版实现
        function table.getn(t) return #t end
    end
    if setfenv == nil then
        -- 5.1 setfenv：对函数替换 _ENV upvalue；level 形式（chunk 顶层 setfenv(1, env)）无法在函数内改调用者环境，
        -- 只返回 env（原版仅 PerformanceAnalysis.lua:1 用到，且 DEBUG_MODE==1 才加载）
        function setfenv(target, env)
            if type(target) == "function" then
                local i = 1
                while true do
                    local name = debug.getupvalue(target, i)
                    if name == nil then break end
                    if name == "_ENV" then
                        debug.setupvalue(target, i, env)
                        break
                    end
                    i = i + 1
                end
            end
            return target
        end
    end
    if getfenv == nil then
        function getfenv() return _G end
    end
    if module == nil then
        -- 5.1 module() 最小实现（cocos/cocos2d/json.lua 等旧文件用；游戏逻辑不走它）
        function module(name)
            local M = rawget(_G, name) or {}
            _G[name] = M
            package.loaded[name] = M
            M._NAME = name
            M._M = M
            M._PACKAGE = name:match("^(.*)%.") or ""
            return M
        end
    end
    -- debug.traceback 5.1/LuaJIT 兼容：5.2 起签名固定为 (message [, level])，
    -- 原版 Helper.lua:1596 有 `debug.traceback(3, msg)` 的 (level, message) 写法（LuaJIT 容忍），
    -- 5.2 会报 bad argument #2 (number expected, got string) 把错误处理器二次炸掉；这里做转置。
    do
        local _raw_tb = debug.traceback
        debug.traceback = function(a, b, c)
            if type(a) == "number" and (b == nil or type(b) == "string") then
                return _raw_tb(b, a)
            end
            return _raw_tb(a, b, c)
        end
    end
end

-- ===== 1. 目录解析 =====
do
    local src = ""
    if debug and debug.getinfo then
        local info = debug.getinfo(1, "S")
        src = info and info.source or ""
    end
    local dir = nil
    if src:sub(1, 1) == "@" then
        dir = src:sub(2):match("^(.*)[/\\][^/\\]+$")
    end
    if dir then
        dir = dir:gsub("\\", "/")
        if not rawget(_G, "PC_SHIMS_DIR") then PC_SHIMS_DIR = dir end
        local client = dir:gsub("[/\\]shims$", "")
        if not rawget(_G, "PC_CLIENT_DIR") then PC_CLIENT_DIR = client end
        local root = client:gsub("[/\\]pc_client$", "")
        if not rawget(_G, "PC_ROOT") then PC_ROOT = root end
    end
    if not rawget(_G, "PC_CLIENT_DIR") then
        if rawget(_G, "PC_ROOT") then
            PC_CLIENT_DIR = PC_ROOT .. "/pc_client"
        else
            error("00_env.lua: 无法定位 PC_CLIENT_DIR/PC_ROOT（请从文件路径加载 shim 或预先设置 PC_CLIENT_DIR）")
        end
    end
    if not rawget(_G, "PC_ROOT") then
        PC_ROOT = PC_CLIENT_DIR:gsub("[/\\]pc_client$", "")
    end
    if not rawget(_G, "PC_SHIMS_DIR") then
        PC_SHIMS_DIR = PC_CLIENT_DIR .. "/shims"
    end
    if not rawget(_G, "PC_ASSETS") then
        PC_ASSETS = PC_ROOT .. "/apk_decrypted/assets"
    end
end

local CLIENT = PC_CLIENT_DIR
local ASSETS = PC_ASSETS

-- ===== 2. 常量表（从 Definition.lua 自动提取，避免加载整个 Definition 的 socket 依赖）=====
dofile(CLIENT .. "/constants.lua")

-- ===== 3. 基础全局函数（游戏代码到处假定它们存在）=====
function MapIsEmpty(t)
    if t == nil then return true end
    for k, v in pairs(t) do return false end
    return true
end

function clone(t)
    if type(t) ~= "table" then return t end
    local r = {}
    for k, v in pairs(t) do r[k] = clone(v) end
    return r
end

function tableCover(dest, src)
    if type(src) ~= "table" then return dest end
    for k, v in pairs(src) do
        if type(v) == "table" and type(dest[k]) == "table" then
            tableCover(dest[k], v)
        else
            dest[k] = clone(v)
        end
    end
    return dest
end

function switch(case, branches)
    local f = branches[case] or branches["default"]
    if type(f) == "function" then return f() end
    return f
end

function string.split(str, sep)
    if str == nil then return {} end
    if type(sep) == "table" then return { str } end
    local ret = {}
    local pattern = "([^" .. tostring(sep or ",") .. "]+)"
    for part in string.gmatch(tostring(str), pattern) do
        table.insert(ret, part)
    end
    return ret
end

function table.keys(t)
    local ks = {}
    for k in pairs(t) do table.insert(ks, k) end
    return ks
end

function table.length(t)
    local n = 0
    for _ in pairs(t) do n = n + 1 end
    return n
end

-- Lua 5.2 兼容：pairs 尊重 __pairs（原版 third.inherit 的实例把字段存在 rawget(self,"__inherit").values，
-- 靠 __pairs 遍历；LuaJIT(LUA52COMPAT)/Cocos 支持，lupa 的纯 Lua 5.1 不认，不打这个补丁
-- Role:trimRoleData() 只能看到 "__inherit" 一个键）。优先 rawget 实例字段 __pairs，其次元表 __pairs。
local _raw_pairs = pairs
function pairs(t)
    if type(t) == "table" then
        local p = rawget(t, "__pairs")
        if p then return p(t) end
        local mt = getmetatable(t)
        if type(mt) == "table" and mt.__pairs then return mt.__pairs(t) end
    end
    return _raw_pairs(t)
end

-- ===== 4. 全局常量 =====
PRINT_MODE = 0
ROLE_AGE_LIMIT = 424
DEBUG_MODE = 2
EMPTY_FUNC = function() end

-- ===== 5. 时间全局（Definition.lua: GetTime 返回服务器同步时间 WEB_TIME）=====
WEB_TIME = os.time()
function GetTime() return WEB_TIME end
function SetTime(t) WEB_TIME = t end
function GetLocalTime() return os.time() end
function Sleep(n) end
function RichPrint() end
function PopText() end
function writeLog() end

-- ===== 6. 调试打印 =====
function printTable(t, indent)
    indent = indent or ""
    if type(t) ~= "table" then print(indent .. tostring(t)) return end
    for k, v in pairs(t) do
        if type(v) == "table" then
            print(indent .. tostring(k) .. " = {")
            printTable(v, indent .. "  ")
        else
            print(indent .. tostring(k) .. " = " .. tostring(v))
        end
    end
end

-- ===== 7. table/string/math 扩展（原版 app/extends，纯工具层，无 UI 依赖）=====
dofile(ASSETS .. "/src/app/extends/tableEx.lua")
dofile(ASSETS .. "/src/app/extends/StringEx.lua")
dofile(ASSETS .. "/src/app/extends/MathEx.lua")

-- ===== cocos 纯 Lua 函数（提供全局 class / iskindof / clone / table.keys 等最终版）=====
dofile(ASSETS .. "/src/cocos/cocos2d/functions.lua")

-- ===== 模块加载兼容（原版大量 require("script.book.literary.lua") 这类带 .lua 后缀写法）=====
-- Lua 5.1 原生 require 会把点当目录分隔：script/book/literary/lua.lua → 找不到。
-- 这里对以 ".lua" 结尾的模块名先剥掉后缀走正常 require 链，失败再回退原始行为。
do
    local _raw_require = require
    function require(name)
        if type(name) == "string" and #name > 4 and name:sub(-4) == ".lua" then
            local ok, mod = pcall(_raw_require, name:sub(1, -5))
            if ok then return mod end
        end
        return _raw_require(name)
    end
end

return true
