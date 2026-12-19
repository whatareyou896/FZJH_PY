--[[
40_storage.lua —— 存储 / 存档 / 加密表 / User 单例（owner: core，CORE-01 已真实化）

两种模式（由 `_PC.storage` 是否存在决定；core/storage.py 的 Storage.attach() 会注入并重载本文件）：

  A. 真实模式（_PC.storage 存在）：
     - cc.UserDefault  -> Storage.ud_get/ud_set/ud_delete/flush（落盘 pc_client/saves/userdefault.json）
     - cc.FileUtils    -> Storage.mkdir/file_exists/read_file/write_file/delete_file（落盘 saves/luaTablePath/<md5>）
     - JMForLua        -> Storage.jm_encrypt/jm_decrypt（复用 jhserver/fz_crypto.py 的 JHHU02 hex 容器）
     - md5 / luaTableEncode / luaTableDecode / createTableToStringCoroutine -> 原版纯 Lua 模块
     - DataBase        -> 原版 `require("app.DataBase")`（本文件不做任何重写）
  B. 降级模式（没有 Storage，例如只 create_runtime() 的裸 Lua 环境）：
     - DataBase 内存桩、加密表恒等、json 空实现（CORE-00 的旧行为，保持属性链可用）

依赖：00_env.lua（常量）、20_third.lua。其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

local PC = rawget(_G, "_PC")
local ST = PC and PC.storage or nil

-- ===== 原版纯 Lua 工具：md5 + tableToString（两种模式都提供）=====
md5 = require("app.extends.md5")
luaTableEncode, luaTableDecode, createTableToStringCoroutine = require("app.extends.tableToString")()

-- ===== 反作弊 / Collection shim =====
Collection = Collection or {}
function Collection:memoryCheat() end
function Collection:recordLoadErrmsg(msg)
    if ST and ST.log then ST.log("loadErr: " .. tostring(msg)) end
end
function createSafeTable(key, tab) return tab end

-- 加密表：明文环境直接返回原表（真实实现会 JMForLua 加密）
function createEncryptTable(tab) return tab end
function createDecryptTable(tab) return tab end
TableProxy = {
    createEncryptedTable = function(self, t) return t end,
    createEncryptedTableRecursive = function(self, t) return t end,
}

-- json shim（逻辑层基本不用；存档走原版 DataBase）
json = {
    encode = function() return "{}" end,
    decode = function() return {} end,
}

if not ST then
    -- ===== B. 降级模式（内存桩）=====
    DataBase = DataBase or {
        _roleData = {},
        getRoleData = function(self) return self._roleData end,
        setRoleData = function(self, d) self._roleData = d end,
    }
    User = require("app.models.user.User")
    return true
end

-- ===== A. 真实模式 =====

-- 1) JMForLua：原版实现走 native `JM:stringEncrypt/Decrypt`，PC 侧改为 Storage 的 JHHU02 容器
JMForLua = JMForLua or {}
function JMForLua:encrypt(str, version)
    if str == nil then return nil end
    return ST.jm_encrypt(tostring(str), version)
end
function JMForLua:decrypt(str)
    if str == nil then return nil end
    return ST.jm_decrypt(tostring(str))
end

-- 2) cc.UserDefault -> 真实 kv（userdefault.json）
local UD = cc.UserDefault
function UD:getInstance() return self end
function UD:getStringForKey(key, default)
    local v = ST.ud_get(tostring(key), default ~= nil and tostring(default) or "")
    if v == nil then v = (default ~= nil) and default or "" end
    return v
end
function UD:setStringForKey(key, value)
    ST.ud_set(tostring(key), tostring(value))
    return true
end
function UD:deleteValueForKey(key)
    ST.ud_delete(tostring(key))
    return true
end
function UD:flush()
    ST.flush()
    return true
end

-- 3) cc.FileUtils -> pc_client/saves/（原版 DataBase 用 getWritablePath().."luaTablePath/"）
local FU = {}
FU.__index = FU
local fu_inst = setmetatable({}, FU)
cc.FileUtils = cc.FileUtils or {}
function cc.FileUtils:getInstance() return fu_inst end
function FU:getWritablePath() return ST.writable_path() end
function FU:createDirectory(path) return ST.mkdir(tostring(path)) == true end
function FU:isFileExist(path) return ST.file_exists(tostring(path)) == true end
function FU:getStringFromFile(path)
    local s = ST.read_file(tostring(path))
    if s == nil then return "" end
    return s
end
-- cocos 原生签名: writeStringToFile(contentStr, fullPath) -> bool
function FU:writeStringToFile(content, path)
    return ST.write_file(tostring(content), tostring(path)) == true end
function FU:deleteFile(path) return ST.delete_file(tostring(path)) == true end
function FU:removeFile(path) return self:deleteFile(path) end

-- 4) 原版 DataBase + User（DataBase.lua 顶层会调 cc.FileUtils:getInstance():getWritablePath()）
DataBase = require("app.DataBase")
User = require("app.models.user.User")

return true
