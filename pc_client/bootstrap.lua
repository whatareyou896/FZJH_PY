--[[
bootstrap.lua —— 兼容入口（CORE-00 起 shim 已拆分到 pc_client/shims/*.lua）

仍然支持被 dofile 直接加载（旧代码 / 手工调试）：按序 dofile 7 个 shim。
新代码请用 pc_client/core/loader.py 的 create_runtime()。

顺序必须与 core/loader.py 的 SHIM_ORDER 一致。
]]

local src = ""
if debug and debug.getinfo then
    local info = debug.getinfo(1, "S")
    src = info and info.source or ""
end
local dir = nil
if src:sub(1, 1) == "@" then
    dir = src:sub(2):match("^(.*)[/\\][^/\\]+$")
end
dir = dir and dir:gsub("\\", "/") or rawget(_G, "PC_CLIENT_DIR")
if not dir then
    error("bootstrap.lua: 无法定位 pc_client 目录（请设置全局 PC_CLIENT_DIR，或以 dofile(文件路径) 加载本文件）")
end

local shimdir = rawget(_G, "PC_SHIMS_DIR") or (dir .. "/shims")

local ORDER = {
    "00_env.lua",
    "10_cc.lua",
    "20_third.lua",
    "30_helper.lua",
    "40_storage.lua",
    "50_net.lua",
    "60_bus.lua",
}

for _, name in ipairs(ORDER) do
    dofile(shimdir .. "/" .. name)
end

return true
