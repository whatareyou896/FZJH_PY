local ForgeSkill = {}
local godweapon = require("script.others.godweapon")
local poison = require("script.others.poison")
local poisonformula = require("script.others.poisonformula")
local IS_NEW_AAAA = true

function ForgeSkill:getForgeKnowledge(bookId)
	for k,book in pairs(godweapon["forgeKnowledges"]) do 
		if book.atlasid == bookId then
			return string.split(book.atlasknowledge,";")
		end
	end
	return nil
end


-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/09 14:47:36
-- @desc 初始化锻造配方
function ForgeSkill:initForgeKnowledge()
	local ForgeKnowledge = {}
	assert(godweapon and godweapon["forgeKnowledges"],type(godweapon)..","..type(godweapon["forgeKnowledges"]))
	for k,book in pairs(godweapon["forgeKnowledges"]) do 
		if type(book) == "table" then
			if type(book.atlasid) == "string" and type(book.atlasknowledge) == "string" then
				-- ForgeKnowledge[book.atlasid] = 
				local knowledgeTab = clone(book)
				knowledgeTab.atlasknowledge = string.split(knowledgeTab.atlasknowledge,";")
				ForgeKnowledge[book.atlasid] = knowledgeTab

				if IS_NEW_AAAA == true then
					local list = string.split(knowledgeTab.level, ";")
					if #list ~= #knowledgeTab.atlasknowledge then
						assert(nil, "表格填写错误，请检查锻造配方表中，知识以及对应解锁等级数量填写不一致。 图谱ID: "..tostring(book.atlasid))
					end

				 	knowledgeTab.zhishiAndLevel = Helper:getDef(knowledgeTab.zhishiAndLevel, {})
					for i,v in ipairs(knowledgeTab.atlasknowledge) do
						knowledgeTab.zhishiAndLevel[v] = list[i]	
					end
					ForgeKnowledge[book.atlasid] = knowledgeTab
				end
			end
		end
	end
	return ForgeKnowledge
end

local pfSkill = {}
-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/09 14:58:41
-- @desc 获取玩家已经学习的锻造知识
function ForgeSkill:getUserFoegeKnowledge()
	return pfSkill
end



local unpfSkill = {} -- 未解锁知识技艺列表


-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/26 21:35:21
-- @desc 获取未解锁的锻造知识
function ForgeSkill:getUserForgeUnLearnKnowledge()
	return unpfSkill
end

-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/26 00:58:30
-- @desc 判断书籍的等级是否达到解锁条件
function ForgeSkill:checkCanGetFoegeKnowledge(currLv,afterLv,skillId)
	if afterLv == currLv then
		return
	end
	local forgeSkill = self:getFoegeKnowledgeInfo()[skillId]
	-- add by XiaoZhiWei 2018/07/04 08:58:30 做一个结果检查
	if MapIsEmpty(forgeSkill) == true then
		return
	end
	if IS_NEW_AAAA == true then
		local list = unpfSkill[skillId]
		--@desc 列表为空的情况
		if not list then
			return
		end
		pfSkill[skillId] = Helper:getDef(pfSkill[skillId], {})
		local needLog = false
		for i = #list, 1, -1 do
			local v = list[i]
			if currLv < tonumber(forgeSkill.zhishiAndLevel[v]) and afterLv >= tonumber(forgeSkill.zhishiAndLevel[v]) then
				table.insert(pfSkill[skillId], v)
				table.remove(unpfSkill[skillId], i)
				-- 提示信息应该要发生改变
				needLog = true
			end
		end
		if needLog == true then
			str = "HIC经过你的不懈努力，你对"..forgeSkill.atlasname.."图谱所记载的知识了解得更深了，你获得了其中的新技艺。"
			RichPrint("main",str)
		end

	else
		if currLv < tonumber(forgeSkill.level) and afterLv >= tonumber(forgeSkill.level) then
			pfSkill[skillId] = forgeSkill.atlasknowledge
			str = "HIC经过你的不懈努力，你对"..forgeSkill.atlasname.."图谱所记载的知识了解得更深了，你获得了其中的新技艺。"
			RichPrint("main",str)
		end
	end
end

-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/10 10:28:27
-- @desc 生成玩家已经学习的锻造知识
function ForgeSkill:initUserFoegeKnowledge()
	-- ★ 2026-10-27：每次都从空表重建，避免重复调用累积/残留旧等级。
	pfSkill = {}
	unpfSkill = {}
	local role = User:getRole()
	local forgeSkill = self:getFoegeKnowledgeInfo()
	local literaryBox = role:getAttr("literaryBox")
	local BookLiterary = require("app.models.book.BookLiterary")
	local levels = {}
	if type(literaryBox) == "table" then
		for _, book in ipairs(literaryBox) do
			if type(book) == "table" and forgeSkill[book.itemId] then
				local lv = BookLiterary:getLv(tonumber(book.exp) or 0)
				levels[book.itemId] = math.max(levels[book.itemId] or 0, lv)
			end
		end
	end
	for itemId, currLv in pairs(levels) do
		local knowledge = forgeSkill[itemId]
		unpfSkill[itemId] = {}
		if IS_NEW_AAAA == true then
			for _, v in ipairs(knowledge.atlasknowledge) do
				local required = tonumber(knowledge.zhishiAndLevel[v])
				if required and currLv >= required then
					pfSkill[itemId] = pfSkill[itemId] or {}
					table.insert(pfSkill[itemId], v)
				else
					table.insert(unpfSkill[itemId], v)
				end
			end
		elseif currLv >= tonumber(knowledge.level) then
			pfSkill[itemId] = knowledge.atlasknowledge
		end
	end

	-- print("-----------------------------------------------")
	-- Helper:print_lua_table(pfSkill)
	-- print("------------------------------------------------")
	-- Helper:print_lua_table(unpfSkill)
	-- -- return pfSkill
end

-- ★ 2026-10-27：按当前 literaryBox 重建锻造知识缓存。
--   GM 直接改书匣等级 / 导入存档 / 切角色都不会走 readBook 的增量路径，
--   不刷新就会一直用登录时建的旧 pfSkill（赤日铁缺战戟等）。
function ForgeSkill:refresh()
	ForgeSkill:clear()
	ForgeSkill:initUserFoegeKnowledge()
end

-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/10 10:35:29
-- @desc 新学习锻造知识
function ForgeSkill:addUserFoegeKnowledge(bookId)
	local forgeSkill = self:getFoegeKnowledgeInfo()
	if unpfSkill[bookId] == nil then
		unpfSkill[bookId] = forgeSkill[bookId].atlasknowledge
		pfSkill[bookId] = {}
	end


	local list = unpfSkill[bookId]





	pfSkill[bookId] = Helper:getDef(pfSkill[bookId], {})

	if IS_NEW_AAAA == true then
		local needLog = false
		for i = #list, 1, -1 do
			local v = list[i]
			if 1 == tonumber(forgeSkill[bookId].zhishiAndLevel[v]) then
				table.insert(pfSkill[bookId], v)
				table.remove(unpfSkill[bookId], i)
				-- 提示信息应该要发生改变
				needLog = true
			end
		end
		if needLog == true then
			local str = "HIC经过你的不懈努力，你对"..forgeSkill[bookId].atlasname.."图谱所记载的知识了解得更深了，你获得了其中的新技艺。"
			RichPrint("main",str)
		end
	else
		if forgeSkill[bookId].level == 1 then
			pfSkill[bookId] = forgeSkill[bookId].atlasknowledge
			local str = "HIC经过你的不懈努力，你对"..forgeSkill[bookId].atlasname.."图谱所记载的知识了解得更深了，你获得了其中的新技艺。"
			RichPrint("main",str)
		end
	end
end
-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/09 15:00:30
-- @desc 从本地读取锻造知识配置表
function ForgeSkill:getFoegeKnowledgeInfo()
	local forgeSkill = DataBase:getLuaTable("ForgeSkill")
	if forgeSkill == nil then
		forgeSkill = {}
	end
	return Helper:getDef(forgeSkill.forge,{})
end



-----------------------------------------------------------------------------------------------------------
-- @author GaoHanZheng
-- @time 2018/01/09 14:58:14
-- @desc 初始化
function ForgeSkill:init()
	local ForgeKnowledge = self:initForgeKnowledge()
	local tab = {
		forge = ForgeKnowledge,
	}
	DataBase:setLuaTable("ForgeSkill",tab)	
    ForgeSkill:initUserFoegeKnowledge() 
end


function ForgeSkill:clear( )
	pfSkill = {}
	unpfSkill = {}
end
return ForgeSkill