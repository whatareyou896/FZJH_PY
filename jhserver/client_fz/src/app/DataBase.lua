local DataBase = {}
local roleKey = "RoleData"
-- 本次进程内每个存档键只备份一次（进入游戏前的上一份好档）。
local _backupDone = {}
-- 保存luaTable的目录
local LUATABLE_PATH = cc.FileUtils:getInstance():getWritablePath().."luaTablePath/"

function DataBase:getData(key)
	local str = cc.UserDefault:getInstance():getStringForKey(key)

	-- 解密读取
	str = JMForLua:decrypt(str)

	local tb = luaTableDecode(str)
	if tb == nil then
		if type(str) == "string" and string.len(str) > 0 and tostring(str) ~= "nil" then
			return json.decode(str)
		end
	else
	end
	return tb
end

function DataBase:setData(key, data, needEncrypt)
	if needEncrypt == nil then
		needEncrypt = true
	end

	local saveStr = ""
	if type(data) == "table" then
		saveStr = luaTableEncode(data)
	else
		saveStr = tostring(data)
	end
	if needEncrypt then
		if DEBUG_MODE == 1 then
		else
			saveStr = JMForLua:encrypt(saveStr)
		end
	end
	cc.UserDefault:getInstance():setStringForKey(key, saveStr)
end

local UPLOAD_INTERVAL_SEC = 0

-----------------------------------------------------------------------------------------------------------
-- @author XiaoZhiWei
-- @time 2017/11/29 00:45:54
-- @desc 协程方式保存存档
function DataBase:createSetDataCoroutine()
	return coroutine.create(
	function(key, data, needEncrypt)
		if needEncrypt == nil then
			needEncrypt = true
		end

		local saveStr = ""

		if type(data) == "table" then
			local tableToStringCoroutine = createTableToStringCoroutine()
			while true do
				local a1, finished
				a1, finished, saveStr = coroutine.resume(tableToStringCoroutine, data)
				if finished == true then
					break
				else
					coroutine.yield()
				end
			end
		else
			saveStr = tostring(data)
		end
		coroutine.yield()

		if needEncrypt then
			if DEBUG_MODE == 1 then
			else
				saveStr = JMForLua:encrypt(saveStr)
			end
		end
		coroutine.yield()

		do
			if DEBUG_MODE == 1 then
				key = md5:getMd5(key) -- 使用key的md5
			else
				key = md5:getMd5(key) -- 使用key的md5
			end
    
            coroutine.yield()

			cc.FileUtils:getInstance():createDirectory(LUATABLE_PATH)

			key = tostring(key)

    		coroutine.yield()

			if IS_ABLE_TO_SAVE_DATA == true then
				cc.FileUtils:getInstance():writeStringToFile(saveStr, LUATABLE_PATH..key)
				if cc.UserDefault:getInstance():getStringForKey("RoleData") ~= nil then
					cc.UserDefault:getInstance():deleteValueForKey("RoleData")
					cc.UserDefault:getInstance():deleteValueForKey(key)
				end

        		coroutine.yield()

				local nTime = GetTime()
				if UPLOAD_INTERVAL_SEC <= 0 then
					local minute = math.random( 20,40 )
					UPLOAD_INTERVAL_SEC = minute * 60
					print("存档上传间隔时间为："..minute.."分钟")
				end

		        coroutine.yield()

				if nTime - Account:getUploadTime() >= UPLOAD_INTERVAL_SEC then
					Account:uploadUserData(EMPTY_FUNC,false,false)
				end
        		coroutine.yield()
			end
		end

		-- cc.UserDefault:getInstance():setStringForKey(key, saveStr)
		coroutine.yield(true)
	end)
end


-----------------------------------------------------------------------------------------------------------
-- @author TangJian
-- @desc 获得字符串
function DataBase:getString(key)
	Helper:getDef(key, "")
	return cc.UserDefault:getInstance():getStringForKey(key)
end

-----------------------------------------------------------------------------------------------------------
-- @author TangJian
-- @desc 设置字符串
function DataBase:setString(key, str)
	Helper:getDef(key, "")
	Helper:getDef(str, "")
	cc.UserDefault:getInstance():setStringForKey(key, str)
end

function DataBase:getDataWithString(key)
	local str = cc.UserDefault:getInstance():getStringForKey(key)
	if type(str) == "string" and str ~= "" and str ~= "nil" then
		return str
	end
	return nil
end

function DataBase:setDataByString(key, str)
	cc.UserDefault:getInstance():setStringForKey(key, str)
end

function DataBase:getRoleData()
	local roleData = self:getLuaTable(roleKey)
	if roleData == nil then
		roleData = self:getData(roleKey)
	elseif type(roleData) ~= "table" then
		roleData = JMForLua:decrypt(roleData)
	else
	end
	if type(roleData) == "table" and type(roleData.userid) == "number" and roleData.userid > 0 then
		return roleData
	end
	return nil, roleData
end

function DataBase:setRoleData(data)
	self:setLuaTable(roleKey, data)
	-- self:setData(roleKey, data)
end

-- 重置玩家数据
function DataBase:resetRoleData()
	self:setLuaTable(roleKey, {})
	-- self:setData(roleKey, nil)
end

-- ★ 2026-11-23（高倍率坏档/登录网络错误）：读档容错 + 上一份好档回退。
--   返回 (table, 是否从备份恢复)
local function decodeSaveFile(path)
	local raw = cc.FileUtils:getInstance():getStringFromFile(path)
	if raw == nil or raw == "" then
		return nil, raw
	end
	local okDec, plain = pcall(function()
		return JMForLua:decrypt(raw)
	end)
	if not okDec or plain == nil then
		return nil, raw
	end
	local ok, tb = pcall(luaTableDecode, plain)
	if ok and type(tb) == "table" then
		return tb, raw
	end
	return nil, raw
end

-- 写文件保存数据, key为文件名, 请使用英文
function DataBase:getLuaTable(key)
	local rawKey = key
	if DEBUG_MODE == 1 and key ~= roleKey then
	else
		key = md5:getMd5(key) -- 使用key的md5
	end

	-- 创建目录
	cc.FileUtils:getInstance():createDirectory(LUATABLE_PATH)

	key = tostring(key)
	local path = LUATABLE_PATH..key
	local backupPath = path..".bak"
	-- 当前档读不出（解密失败/语法坏/半截）时自动回退上一份好档。
	local tb, raw = decodeSaveFile(path)
	if tb ~= nil then
		-- 启动后第一次成功读档就把当前好档留成 .bak；之后坏档可回退。
		if raw ~= nil and raw ~= "" and
				cc.FileUtils:getInstance():isFileExist(backupPath) ~= true then
			cc.FileUtils:getInstance():writeStringToFile(raw, backupPath)
		end
		return tb
	end
	local backupTb, backupRaw = decodeSaveFile(backupPath)
	if backupTb ~= nil then
		local err = rawKey .. " file luaTable decode error，已回退 .bak"
		print("DataBase:getLuaTable recover "..err)
		Collection:recordLoadErrmsg(err)
		-- 把坏档留证，并把备份恢复成当前档（原始密文直接写回，不再加密一次）。
		if raw ~= nil and raw ~= "" then
			cc.FileUtils:getInstance():writeStringToFile(raw, path..".bad")
		end
		cc.FileUtils:getInstance():writeStringToFile(backupRaw, path)
		return backupTb
	end
	if raw ~= nil and raw ~= "" then
		local err = rawKey .. " file luaTable decode error: " .. tostring(tb)
		print("DataBase:getLuaTable error "..err)
		Collection:recordLoadErrmsg(err)
	end
	return nil
end

-- 读文件数据, key为文件名, 请使用英文
function DataBase:setLuaTable(key, tb, ver)
	if DEBUG_MODE == 1 and key ~= roleKey then
	else
		key = md5:getMd5(key) -- 使用key的md5
	end

	if PRINT_MODE == 1 then
		-- print("function DataBase:setLuaTable(key, tb)")
	end
	-- 创建目录
	cc.FileUtils:getInstance():createDirectory(LUATABLE_PATH)

	key = tostring(key)
	if type(tb) ~= "table" then
		return false
	end
	local path = LUATABLE_PATH..key
	-- 每次会话只留一次“进入游戏前的好档”，避免每次自动保存都解密整档。
	if not _backupDone[key] then
		_backupDone[key] = true
		local oldRaw = cc.FileUtils:getInstance():getStringFromFile(path)
		if oldRaw ~= nil and oldRaw ~= "" then
			cc.FileUtils:getInstance():writeStringToFile(oldRaw, path..".bak")
		end
	end
	local okEnc, luaTableStr = pcall(luaTableEncode, tb)
	if not okEnc or luaTableStr == nil then
		Collection:recordLoadErrmsg("RoleData luaTableEncode error: "..tostring(luaTableStr))
		return false
	end
	if PRINT_MODE == 1 then
		print("luaTablePath..key = "..path)
	end
	if DEBUG_MODE == 1 then
	else
		luaTableStr = JMForLua:encrypt(luaTableStr, ver) -- 加密
	end
	return cc.FileUtils:getInstance():writeStringToFile(luaTableStr, path)
end

return DataBase
