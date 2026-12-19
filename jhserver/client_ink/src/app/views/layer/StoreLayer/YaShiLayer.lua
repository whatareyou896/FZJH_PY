local YaShiLayer = class("YaShiLayer", cc.Layer)
local TaskConst = require("app.models.Task2.TaskConst")
local DialogALayer = require("app.views.layer.DialogLayer.DialogALayer")

function YaShiLayer:create()
	local p = YaShiLayer:new()
	p:init()
	return p
end

-- 初始化
function YaShiLayer:init()
	local UI = require("Layer/StoreUI/YaShiUI.lua").create()['root']
	UI:addTo(self)
	Helper:convertUI(self)

	-- ★ 双按钮（老板 2026-10-22 决策）：布局里**只有** `Button_buy` 一个按钮节点，
	--   「领取专属福利」是**运行时造**的。为什么这么选见下面那段大注释。
	self:buildClaimButton()
	self:setButtonClaim()

	self:setPanelBack()
	self:setVisible(false)
	self.buyTimeLimit = 24 * 3600
	--0 可申请购买 1 可领取福利 2已领取福利
	self.state = 0
end

function YaShiLayer:show(expiredTime, exchangeCount, callback)
	Game:updatePayInfo()

	-- 手谈渠道直接关闭充值 
	if Game:getChannelId() == "shoutan" then
		PopupLayerController:hideLayer("YaShiLayer", function(layer)
			self:hide()
		end)
		return
	end

	self.YaShiTime = expiredTime
	self.exchangeCount = exchangeCount
	self.callback = callback

	self:initState()
	self:setTextEarn()
	self:setTextTime()
	self:setCost()
	self:setButtonName()
	self:setButtonBuy()
	self:setHongDian()
	self:setVisible(true)
end

function YaShiLayer:refreshUI()
	self:initState()
	self:applyButtonLayout()
	self:setClaimUsable()
	self:setHongDian()
	self:setButtonName()
	self:setCost()
	self:setTextTime()
	if self.callback then
		self.callback()
	end
end

function YaShiLayer:setTextEarn()
	local value = Helper:getRoundNumber(TaskConst:getHangUpTaskConfigValue("yaShiAwardExpAdd") * 100)
    self.Text_1:setString(string.format("      解锁江湖雅士权益的玩家，可以在当前挂机任务中，额外获得%s%%的基础任务收益。（任务基础收益是指不含福缘、走穴十四针、传承的额外加成下获得的当前挂机任务基础任务收益，而江湖雅士所增加的%s%%，是指增加%s%%玩家当前任务基础收益。）",value,value,value))
end

function YaShiLayer:setTextTime()
	local desc = "未获得该身份"
	if self.YaShiTime ~= 0 and self.YaShiTime > GetTime() then
		local time = self.YaShiTime - GetTime()
		if time > 60 then
			local day = math.floor( time / (3600 * 24))
			local hours = math.floor((time / 3600) % 24)
			local minutes = math.floor((time / 60) % 60)
			desc = "剩余 "..tostring(day).."天 "..tostring(hours).." 小时"..tostring(minutes).." 分"
		end
	end	
	self.Text_time:setString(desc)
end

function YaShiLayer:setCost()
	if self.state == 0 then
		self.Text_cost:setString("(30元/月)")
	else
		self.Text_cost:setString("")
	end
end

--- 「申请 / 续期」那条路（左键 `Button_buy`）。
--  ★ 双按钮改动（老板 2026-10-22）：这里**删掉了**原版开头的一段
--        if self.state == 1 or self.state == 2 then
--            PopupLayerController:showLayer("YaShiBenefitPresenter", ...) ; return
--        end
--    即"已拥有时这个按钮改开兑换页"。现在兑换页归 `Button_claim`，
--    本按钮**恒定**只走「申请 / 续期」—— 这就是老板要的"两者互不干扰"。
function YaShiLayer:setButtonBuy()
	self.Button_buy:releaseFunc(function()
		if not self:checkCanRenew() then
			return
		end

		PopupLayerController:showLayer("StoreDialogLayer", function(layer)
			local item = 
			{
				dsc1 = "确定购买可获得【江湖雅士】身份",
				name = "江湖雅士",
				number = 0,
				itemId = "yashi",
				price = "30元/月",
			}

			layer:show(item,function()
				self:getShenQingFunc("com.mkjump.fzjha.product124")
			end)
		end)
	end)
end

function YaShiLayer:initState()
	if self.exchangeCount > 0 then
		self.state = 1
	elseif self.exchangeCount == 0 then
		if self.YaShiTime - GetTime() > self.buyTimeLimit then
			self.state = 2 
		else
			self.state = 0
		end
	end
end

function YaShiLayer:setButtonName()
	-- 左键恒是「申请 / 续期」，右键才是「领取专属福利」。
	-- 未订阅（state 0）时右键整颗隐藏、左键回到居中 —— 见 applyButtonLayout。
	if self.state == 0 then
		self.Text_buttonName:setString("申请")
	else
		self.Text_buttonName:setString("续期")
	end
	self.Text_claimName:setString("领取专属福利")
end

function YaShiLayer:setHongDian()
	-- 红点语义不变：`state == 1` 就是"有额度可领"。两颗一起点，
	-- 未订阅时右键本来就不可见，所以不会误亮。
	local hot = (self.state == 1)
	self.Image_hongdian:setVisible(hot)
	self.Image_claimHongdian:setVisible(hot)
end

function YaShiLayer:setPanelBack()
	self.Panel_back:releaseFunc(function()
		PopupLayerController:hideLayer("YaShiLayer", function(layer)
			layer:hide()
		end)
	end)
end

-- ===========================================================================
-- 双按钮（老板 2026-10-22 决策）
-- ---------------------------------------------------------------------------
-- 需求原话：「订阅完之后应该是申请和领取兑换额度双按钮，一个负责续期一个负责
-- 领取内容，两者互不干扰」。
--
-- 为什么**运行时造**按钮而不是改布局文件
-- --------------------------------------
-- `res/Layer/StoreUI/YaShiUI.lua` 是 Cocos Studio 生成的，节点集合是
--   Button_buy / Image_back / Image_hongdian / ListView_1 / Panel_1..5 /
--   Panel_back / Text_1..5 / Text_buttonName / Text_cost / Text_time / Text_title*
-- —— **只有 `Button_buy` 一个按钮**，没有第二个现成节点。
--
-- 两条路：
--   ① 往生成布局里再插一个节点 —— 得先推平它的锚点/坐标系（`Image_back` 自己用
--      `setPosition(540, 978)` 配 `setPositionPercentX(0.5)`，子节点却按
--      1048×1258 算百分比），推错就飞出屏幕，而且**只能在真机上才发现**；
--   ② 运行时克隆一个，几何**从 `Button_buy` 反推** —— 它在哪个坐标系里都无所谓，
--      "左移半个身位 + 半个间距"必然是并排的。
-- 选 ②：只需补 `YaShiLayer.lua` **一个文件**，那个 24KB 生成布局保持官方原样。
-- ===========================================================================

--: 两个按钮的横向间距。`Button_buy` 宽 365、`Image_back` 宽 1048
--  ⇒ 并排占 365*2+40 = 770，左右边距各 139，不会顶到边框。
local CLAIM_BTN_GAP = 40

--- 造「领取专属福利」按钮（挂到 `Button_buy` 的同一个父节点 `Image_back` 上）。
--  样式逐项照抄 `YaShiUI.lua:137-211` 里 `Button_buy` / `Text_buttonName` /
--  `Image_hongdian` 的烘焙值，保证两颗按钮长得一模一样。
function YaShiLayer:buildClaimButton()
	local src = self.Button_buy
	local size = src:getContentSize()
	local w, h = size.width, size.height

	local btn = ccui.Button:create()
	btn:ignoreContentAdaptWithSize(false)
	btn:loadTextureNormal("Image/BaseUI/btn-brown-figure.png", 0)
	btn:setTitleFontName("Font/default.ttf")
	btn:setTitleFontSize(48)
	btn:setScale9Enabled(true)
	btn:setCapInsets({x = 65, y = 51, width = 1, height = 1})
	btn:setName("Button_claim")
	btn:setCascadeColorEnabled(true)
	btn:setCascadeOpacityEnabled(true)
	btn:setContentSize(w, h)
	btn:setPosition(src:getPosition())
	src:getParent():addChild(btn)

	-- 标题：`YaShiUI.lua:165-183` 的样式（48 号、描边 5、内容区 350×60）
	local text = ccui.Text:create()
	text:ignoreContentAdaptWithSize(false)
	text:setFontName("Font/default.ttf")
	text:setFontSize(48)
	text:setString("领取专属福利")
	text:setTextHorizontalAlignment(1)
	text:setTextVerticalAlignment(1)
	text:enableOutline({r = 26, g = 26, b = 26, a = 255}, 5)
	text:setName("Text_claimName")
	text:setCascadeColorEnabled(true)
	text:setCascadeOpacityEnabled(true)
	text:setContentSize(w * 0.9589, h * 0.5941)
	text:setPosition(w / 2, h / 2)
	btn:addChild(text)

	-- 红点：位置**直接沿用** `Image_hongdian` 在 `Button_buy` 里的偏移
	-- （`YaShiUI.lua:200` 烘焙值 (347.5344, 84.8870)，相对 365×101 的按钮）。
	-- 两颗按钮同尺寸 ⇒ 同一个偏移直接可用。
	local dot = ccui.ImageView:create()
	dot:ignoreContentAdaptWithSize(false)
	dot:loadTexture("Image/UI/TeacherUI/hongdian.png", 0)
	dot:setName("Image_claimHongdian")
	dot:setCascadeColorEnabled(true)
	dot:setCascadeOpacityEnabled(true)
	dot:setContentSize(21, 21)
	dot:setPosition(self.Image_hongdian:getPosition())
	dot:setVisible(false)
	btn:addChild(dot)

	self.Button_claim = btn
	self.Text_claimName = text
	self.Image_claimHongdian = dot
	-- 记下 `Button_buy` 的原始位置：未订阅时要还原成"单按钮居中"
	self.buttonBuyHomeX = src:getPositionX()
	btn:setVisible(false)
end

--- 右键 = 「领取专属福利」→ 开兑换页。**只有已订阅（state 1/2）才会走到这里**，
--  因为未订阅时按钮整颗隐藏（见 `applyButtonLayout`）。
function YaShiLayer:setButtonClaim()
	self.Button_claim:releaseFunc(function()
		if self.state ~= 1 and self.state ~= 2 then
			return
		end
		PopupLayerController:showLayer("YaShiBenefitPresenter", function(layer)
			layer:showLayer(self.exchangeCount, function(yaShiTime, exchangeCount)
				self.exchangeCount = exchangeCount
				self.YaShiTime = yaShiTime
				self:refreshUI()
			end)
		end)
	end)
end

--- 未订阅：单按钮（「申请」）居中；已订阅：双按钮左右并排。
--  并排几何：以 `Button_buy` 原位为中心，各外移 (宽 + 间距) / 2
--  ⇒ 365 / 40 时两颗中心落在原位 ∓ 202.5，即 321.5 / 726.5。
function YaShiLayer:applyButtonLayout()
	local paired = (self.state == 1 or self.state == 2)
	local w = self.Button_buy:getContentSize().width
	if paired then
		self.Button_buy:setPositionX(self.buttonBuyHomeX - (w + CLAIM_BTN_GAP) / 2)
		self.Button_claim:setPositionX(self.buttonBuyHomeX + (w + CLAIM_BTN_GAP) / 2)
	else
		self.Button_buy:setPositionX(self.buttonBuyHomeX)
	end
	self.Button_claim:setVisible(paired)
end

--- 「续期」的前置检查：返回 true = 放行。
--
--  ★ 原版这里是一条 **24 小时时间闸**（就写在 `setButtonBuy` 里）：
--        if self.YaShiTime ~= 0 and self.YaShiTime > GetTime() + self.buyTimeLimit then
--            PopText("你已拥有此身份，剩余时间为24小时内可再次购买")
--            return
--        end
--    语义是「剩余时间超过 24h 时不许再买」。
--
--    按老板 2026-10-22 第 3 条「取消掉所有的相关时间限制」**整条拆掉**；
--    顺带解决双按钮带来的观感问题：现在「续期」是恒定可见的独立按钮，
--    若再拦人，玩家会以为按钮点坏了。
--    ★ 要恢复原行为：把 `return true` 换回上面那段判据即可
--      （`self.buyTimeLimit` 字段保留未删，仍在 `init()` 里赋值）。
function YaShiLayer:checkCanRenew()
	return true
end

--- 「领取专属福利」在**额度为 0** 时怎么表现 —— **老板 2026-10-22 定案：不做特殊处理。**
--
--  背景：老板选了甲「如实」—— 服务端已拥有就照账本原值回，**不兜底、不顶格**
--  （`fz_api/shop_store.py:welfare_point_out`）。于是额度花完之后 `exchangeCount == 0`、
--  `state == 2`：`Button_claim` 仍然可见（`applyButtonLayout` 只看 state 1/2），
--  点进去兑换页每一件都会弹「可用额度不足」。
--
--  老板原话：「（留空）—— 按钮永远可点，点了看到「可用额度不足」。诚实」。
--  ⇒ 保留空实现：**不置灰、不改文案、不加引导**，玩家看到的就是真实状态，
--    「该去续期了」由他自己推出来（左键那颗「续期」就是唯一出口）。
--
--  ★ 这个函数仍被 `refreshUI()` 调用着（钩子留着）。将来若要改成置灰，
--    **必须能双向切换** —— `setBright(false)` 与 `setTouchEnabled(false)` 都要有
--    配对的恢复分支；只写"关"不写"开"的话，第一次进 state 2 关掉之后，
--    续期把额度补回来也不会再亮。
function YaShiLayer:setClaimUsable()
end

-- 申请部分逻辑处理
function YaShiLayer:getShenQingFunc(key)
	if self.Is_Click == true or key == nil then
		return
	end
	self.Is_Click = true
	HttpManagerEx:checkPaySign(key,function(status, errcode, errmsg, data, isEncrypted)
		if status == 200 then
			if errcode == 0 then
				local dialog = DialogALayer:getInstance()
				dialog:show("正在充值,请稍后")
				dialog:setBack(false)
				dialog:setButton1()
				dialog:setButton2()
				
				SdkMethod:IosPurchase_SetCallback(function(eventName)
					if not eventName or string.len(eventName) <= 0 then
						PopText("异常，请联系客服人员")
						return
					end
					local errcode = tonumber(eventName)
			
					local text 
					if errcode == 1 then
						text = "仅支持IOS7以上系统"
					elseif errcode == 2 then
						text = "不允许程序内付费，玩家关闭了应用内购买功能"
					elseif errcode == 3 then
						text = "没有该商品"
					elseif errcode == 4 then
						text = "购买出错"
						HttpManagerEx:updateOrderState()
					elseif errcode == 7 then
						text = "已经购买过此商品"
					elseif errcode == 9 then
						text = "交易失败"
						HttpManagerEx:updateOrderState()
					elseif errcode == 12 then
						text = "错误的头信息"
					elseif 13 <= errcode and errcode <= 14  then
						text = "服务器异常，物品可能延迟到账"
					elseif 15 <= errcode and errcode <= 20  then
						text = "请勿使用非法渠道购买物品"
					elseif errcode == 21 then
						text = "未知错误"
					elseif errcode == 22 then
						text = "订单ID获取失败,请重新尝试"
					elseif errcode == 23 then
						text = "交易失败，订单ID非法。"
					elseif errcode == 24 then
						text = "订单异常，服务器无法获取订单信息。"
					elseif errcode == 25 then
						text = "角色存档数据不存在，请联系客服。"
					elseif errcode == 26 then
						text = "取消登录"
					elseif errcode == 27 then
						text = "放弃支付"
						HttpManagerEx:updateOrderState()
					elseif errcode == 28 then
						text = "登录成功"
					elseif errcode == 29 then
						text = "登录失败"
					elseif errcode == 30 then
						text = "订单已提交或处理中"
					elseif errcode == 31 then
						text = "登录状态过期"
					else
						text = ""
					end
			
					if errcode == 0 then
						-- 真实价格,支付渠道1:游戏客户端
						Mob.pay(30, 21, "江湖雅士", 1, 30)
						PopText("恭喜你成为【江湖雅士】，有效期30天", cc.c3b(246,244,80))
						self.Is_Click = false
						self.YaShiTime = GetTime() + 30*24*60*60
						User:getRole():updateYaShiStatus(self.YaShiTime)
						self.exchangeCount = 1000
						self:refreshUI()
						dialog:hide()
					else
						PopText(text)
					end
			
					if text ~= "" then
						self.Is_Click = false
						dialog:hide()
					end
				end)
				SdkMethod:IosPurchase_BuyItem(key)
			else
				self.Is_Click = false
				PopText(errmsg)
			end
		else
			self.Is_Click = false
			PopText(errmsg)
		end
	end, IS_SHOW_WAITING)
end

Helper:classDefNodeGetInstance(YaShiLayer)
return YaShiLayer
