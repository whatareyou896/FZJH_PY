--[[
50_net.lua —— 网络层 shim（owner: core，CORE-05 真实化）

对应原版：
  third/http/Request.lua        cc.XMLHttpRequest 的薄封装（Response 回调 status / response）
  app/extends/Http/BaseHttp.lua 请求体加密 / 响应头 time-nonce-signature 校验
  app/extends/Http/Http.lua     在协程里等待回调（MainCoroutinePool/CoroutineStack 每帧 pump 驱动）

提供：
  1. DOMAIN / PC_NET_ROOT：
       PC_NET_ROOT = "http://127.0.0.1:7900/"        （原版 FzLocalServer 改写后的私服根）
       DOMAIN      = PC_NET_ROOT .. "api/v5/"         （与 BaseHttp init(): Game:getDomain().."api/v5/" 一致）
       T_TOKEN     = ""（若未定义；get_token 后由调用方回填）
  2. 全局 json：
       40_storage.lua 留的是空桩（encode 恒 "{}"/decode 恒 {}）；本层加载后换成原版
       third.json.json（20_third 已把真实现挂在 third.json）。写法幂等，可被 _PC_NET_SHIM 重装。
  3. JMForLua:encrypt(str, version) / decrypt(str)：
       走 Python 桥 `_PC_NET`（core/net.py → jhserver/fz_crypto.py 容器）：
         - JHHU02 固定钥（默认 / 存档 / 握手）
         - FZJH03 会话钥（exchange_publickey 下发的密钥表，register_keys 登记后用于 /api/v5/*）
       无 `_PC_NET`（例如没挂 NetRuntime 的裸运行时）时回退到 40_storage 的 ST.jm_* 或恒等。
  4. cc.XMLHttpRequest（Python 线程池 + 主线程回调）：
       cc.XMLHttpRequest:new() → xhr（open / setRequestHeader / send / getAllResponseHeaders /
       registerScriptHandler / unregisterScriptHandler / onreadystatechange / abort / release）
       字段：readyState(0..4) / status / response / responseText / responseType / timeout。
       send() 把请求交给 `_PC_NET.submit(rid, method, url, headers, body, timeout)`；
       Python 后台线程（requests）执行，结果由主线程 pump（_PC_CC 每帧调度，队列空即摘除，
       不留下调度器残留）取回并调用 Lua 回调 —— Lua 回调永远只在主线程发生。
       没有 `_PC_NET` 时在下一帧以 status=0 失败回调（不挂死）。
  5. Net 辅助表：
       Net.parse_headers(raw) -> map（小写 key）
       Net.verify_signature(raw_headers, body, token|nil) -> ok, map, expected
       Net.is_signature_exempt(url) -> bool（get_time/get_token/report_cheat/getWebConfig）
       Net.request(method, url, headers, body, timeout, callback) -> xhr
       Net.handshake(callback) -> xhr（POST /api/service/exchange_publickey；
                                     解密 data 并登记 FZJH03 会话钥，callback(ok, info)）
       Net.decode_response(raw_body) -> table（JMForLua:decrypt + json.decode）

依赖：00_env、10_cc（_PC_CC）、20_third、30_helper、40_storage；Python 侧 core/net.py 提供 `_PC_NET`。
其他 agent 只读；缺口写 pc_client/shims/requests/<module>.lua。
]]

local M = {}
_PC_NET_SHIM = M

-- ===== 1. 私服地址与 token 默认值 =====
PC_NET_ROOT = rawget(_G, "PC_NET_ROOT") or "http://127.0.0.1:7900/"
DOMAIN = rawget(_G, "DOMAIN") or (PC_NET_ROOT .. "api/v5/")
if rawget(_G, "T_TOKEN") == nil then T_TOKEN = "" end

-- ===== 2. 全局 json：把 40_storage 的空桩换成原版 third.json.json =====
-- CORE-08：[mod_biwu] BaseHttp.lua:236 json.encode(sendData) 遇 mixed-key table
--   （含 function/userdata 键或值）会报 invalid table。这里对 encode 做一次幂等包装：
--   编码前递归浅拷贝、剔除不可编码的键/值；正常数据完全不变。
local function clean_for_json(v, depth)
    if type(v) ~= "table" then
        if type(v) == "function" or type(v) == "userdata" or type(v) == "thread" then
            return nil
        end
        return v
    end
    if depth > 32 then return nil end
    local out = {}
    for k, val in pairs(v) do
        local kt = type(k)
        if kt ~= "function" and kt ~= "userdata" and kt ~= "thread" then
            local cleaned = clean_for_json(val, depth + 1)
            if cleaned ~= nil then out[k] = cleaned end
        end
    end
    return out
end

local function bind_json()
    local cur = rawget(_G, "json")
    if type(cur) == "table" and rawget(cur, "_version") ~= nil then return end
    local ok, mod = pcall(require, "third.json.json")
    if ok and type(mod) == "table" then
        if rawget(mod, "_pc_encode_cleaned") ~= true and type(mod.encode) == "function" then
            local raw_encode = mod.encode
            -- 全项目调用约定均为点号 json.encode(val)，故签名只收 value
            mod.encode = function(value)
                if type(value) == "table" then value = clean_for_json(value, 0) end
                return raw_encode(value)
            end
            mod._pc_encode_cleaned = true
        end
        rawset(_G, "json", mod)
    end
end
M.bind_json = bind_json
bind_json()

-- ===== 3. JMForLua：JHHU02 固定钥 + FZJH03 会话钥 =====
local function bind_jm()
    JMForLua = JMForLua or {}
    local J = JMForLua
    local raw_enc, raw_dec = J.encrypt, J.decrypt
    if raw_enc == J._pc_enc then raw_enc = J._pc_prev_enc end
    if raw_dec == J._pc_dec then raw_dec = J._pc_prev_dec end
    J._pc_prev_enc, J._pc_prev_dec = raw_enc, raw_dec

    local function enc(self, str, version)
        if str == nil then return nil end
        local n = rawget(_G, "_PC_NET")
        if n ~= nil and n.jm_encrypt ~= nil then
            return n.jm_encrypt(tostring(str), version)
        end
        if raw_enc ~= nil then return raw_enc(self, str, version) end
        return tostring(str)
    end
    local function dec(self, str)
        if str == nil then return nil end
        local n = rawget(_G, "_PC_NET")
        if n ~= nil and n.jm_decrypt ~= nil then
            return n.jm_decrypt(tostring(str))
        end
        if raw_dec ~= nil then return raw_dec(self, str) end
        return tostring(str)
    end

    J._pc_enc, J._pc_dec = enc, dec
    J.encrypt, J.decrypt = enc, dec
end
M.bind_jm = bind_jm
bind_jm()

-- 供 core/net.py 的 attach() 调用：40_storage.lua 重载后重新接管 json / JMForLua
function M.reinstall()
    bind_json()
    bind_jm()
end

-- ===== 4. cc.XMLHttpRequest =====
local XHR = {}
local XHR_MT = { __index = XHR }

local active = {}        -- rid -> xhr（等待主线程 pump 取回）
local local_fail = {}    -- { {x=xhr, r=result}, ... }（没有 _PC_NET 时的本地失败队列）
local pump_handle = nil
local xhr_seq = 0

local function is_fn(f)
    local t = type(f)
    return t == "function" or t == "userdata"
end

local function ensure_pump()
    if pump_handle ~= nil then return end
    local CC = rawget(_G, "_PC_CC")
    if CC == nil or type(CC.schedule) ~= "function" then return end
    pump_handle = CC.schedule(function()
        local net = rawget(_G, "_PC_NET")
        if #local_fail > 0 then
            local fs = local_fail
            local_fail = {}
            for _, it in ipairs(fs) do
                if not it.x._done_flag then
                    it.x._done_flag = true
                    it.x.readyState = 4
                    it.x.status = tonumber(it.r.status) or 0
                    it.x.responseText = it.r.body or ""
                    it.x.response = it.r.body or ""
                    it.x._res_headers = it.r.headers or ""
                    it.x._error = it.r.error
                    if is_fn(it.x.onreadystatechange) then
                        pcall(it.x.onreadystatechange, it.x)
                    end
                    if is_fn(it.x._handler) then pcall(it.x._handler) end
                end
            end
        end
        if net ~= nil and net.pop ~= nil then
            while true do
                local r = net.pop()
                if r == nil then break end
                local x = active[r.id]
                if x ~= nil then
                    active[r.id] = nil
                    x._done_flag = true
                    x.readyState = 4
                    x.status = tonumber(r.status) or 0
                    x.responseText = r.body or ""
                    x.response = r.body or ""
                    x._res_headers = r.headers or ""
                    x._error = r.error
                    x._worker_thread = r.thread
                    if is_fn(x.onreadystatechange) then
                        pcall(x.onreadystatechange, x)
                    end
                    local h = x._handler
                    if is_fn(h) then pcall(h) end
                end
            end
        end
        if pump_handle ~= nil and next(active) == nil and #local_fail == 0 then
            local CC = rawget(_G, "_PC_CC")
            if CC ~= nil and type(CC.unschedule) == "function" then
                CC.unschedule(pump_handle)
            end
            pump_handle = nil
        end
    end, 0, -1, 0, "script")
end

function XHR:new()
    return setmetatable({
        responseType = 0,
        readyState = 0,
        status = 0,
        responseText = "",
        response = "",
        timeout = 10,
        withCredentials = false,
        _req_headers = {},
        _res_headers = "",
        _method = nil,
        _url = nil,
        _async = true,
        _body = nil,
        _handler = nil,
        onreadystatechange = nil,
        _id = nil,
        _done_flag = false,
    }, XHR_MT)
end

function XHR:open(method, url, async)
    self._method = tostring(method or "GET")
    self._url = tostring(url or "")
    self._async = (async ~= false)
    self.readyState = 1
    if is_fn(self.onreadystatechange) then pcall(self.onreadystatechange, self) end
    return self
end

function XHR:setRequestHeader(k, v)
    if k == nil then return self end
    self._req_headers[tostring(k)] = (v == nil) and "" or tostring(v)
    return self
end

function XHR:send(body)
    if body == nil then body = "" end
    if type(body) ~= "string" then body = tostring(body) end
    self._body = body
    self._done_flag = false
    self.readyState = 1
    xhr_seq = xhr_seq + 1
    local rid = xhr_seq
    self._id = rid

    local net = rawget(_G, "_PC_NET")
    if net == nil or net.submit == nil then
        local_fail[#local_fail + 1] = {
            x = self,
            r = { status = 0, body = "", headers = "", error = "no _PC_NET bridge (attach core.net.NetRuntime)" },
        }
        ensure_pump()
        return self
    end

    local ok = net.submit(rid, self._method or "GET", self._url or "",
                          self._req_headers, body, self.timeout or 10)
    if ok == false then
        local_fail[#local_fail + 1] = {
            x = self,
            r = { status = 0, body = "", headers = "", error = "submit failed" },
        }
    else
        active[rid] = self
    end
    ensure_pump()
    return self
end

function XHR:getAllResponseHeaders()
    return self._res_headers or ""
end

function XHR:registerScriptHandler(fn)
    self._handler = fn
    return self
end

function XHR:unregisterScriptHandler()
    self._handler = nil
    return self
end

function XHR:abort()
    local id = self._id
    if id ~= nil then
        if active[id] ~= nil then active[id] = nil end
        local net = rawget(_G, "_PC_NET")
        if net ~= nil and net.cancel ~= nil then pcall(net.cancel, id) end
    end
    self.readyState = 0
    self.status = 0
    return self
end

function XHR:release()
    -- cocos 3.x 里 release 会释放原生对象；无头版只摘掉回调引用（兼容 UpdateLayer 等原版调用）
    self._handler = nil
    return self
end

cc = cc or {}
local XHRClass = {}
function XHRClass:new()
    return XHR:new()
end
function XHRClass:create()
    return XHR:new()
end
rawset(cc, "XMLHttpRequest", XHRClass)
-- 10_cc.lua 的 cc 带 __index 自动 stub（读未知 key 会生成占位表/函数），常量必须 rawset 真值
for k, v in pairs({
    XMLHTTPREQUEST_RESPONSE_STRING = 0,
    XMLHTTPREQUEST_RESPONSE_ARRAY_BUFFER = 1,
    XMLHTTPREQUEST_RESPONSE_BLOB = 2,
    XMLHTTPREQUEST_RESPONSE_DOCUMENT = 3,
    XMLHTTPREQUEST_RESPONSE_JSON = 4,
}) do
    if type(rawget(cc, k)) ~= "number" then rawset(cc, k, v) end
end

-- ===== 5. Net 辅助（签名校验 / 请求 / 握手）=====
Net = rawget(_G, "Net") or {}

function Net.parse_headers(raw)
    local out = {}
    if type(raw) ~= "string" then return out end
    for line in string.gmatch(raw, "[^\r\n]+") do
        local k, v = string.match(line, "^%s*([^:]+):%s*(.-)%s*$")
        if k ~= nil then out[string.lower(k)] = v end
    end
    return out
end

function Net.is_signature_exempt(url)
    local SKIP = { "get_time", "get_token", "report_cheat", "getWebConfig" }
    local u = tostring(url or "")
    for _, v in ipairs(SKIP) do
        if string.find(u, v, 1, true) ~= nil then return true end
    end
    return false
end

--- 响应头签名校验（与原版 BaseHttp:getDecyptResponseWithCheckCheat 同式）：
---   signature == md5(time & "&" & nonce & "&" & response & "&" & T_TOKEN)
--- 返回 (ok, headerMap, expected)；(nil, map, errmsg) 表示缺 md5/必要头。
function Net.verify_signature(raw_headers, body, token)
    local map = Net.parse_headers(raw_headers)
    if map["time"] == nil or map["nonce"] == nil or map["signature"] == nil then
        return false, map, "missing time/nonce/signature"
    end
    local md5mod = rawget(_G, "md5")
    if md5mod == nil or md5mod.getMd5 == nil then
        return nil, map, "md5 module unavailable"
    end
    local tok = token
    if tok == nil then tok = rawget(_G, "T_TOKEN") or "" end
    local expected = md5mod:getMd5(table.concat(
        { map["time"], map["nonce"], body or "", tostring(tok) }, "&"))
    if map["signature"] == expected then return true, map, expected end
    return false, map, expected
end

function Net.decode_response(raw_body)
    local plain = JMForLua:decrypt(raw_body)
    local ok, doc = pcall(json.decode, plain)
    if ok then return doc, plain end
    return nil, plain
end

--- 发起一个异步请求；callback(status, response, xhr) 在主线程收到响应时调用。
function Net.request(method, url, headers, body, timeout, callback)
    local xhr = cc.XMLHttpRequest:new()
    xhr.responseType = cc.XMLHTTPREQUEST_RESPONSE_STRING
    xhr:open(method or "get", url, true)
    xhr.timeout = timeout or 10
    if type(headers) == "table" then
        for k, v in pairs(headers) do xhr:setRequestHeader(k, v) end
    end
    if callback ~= nil then
        xhr:registerScriptHandler(function()
            callback(xhr.status, xhr.response, xhr)
        end)
    end
    xhr:send(body == nil and "" or body)
    return xhr
end

--- 握手：POST /api/service/exchange_publickey；响应是 JHHU02 容器，解开后 data 是密钥表。
--- callback(ok, info)；info = { errcode, keys, raw }。
function Net.handshake(callback)
    local url = (rawget(_G, "PC_NET_ROOT") or "http://127.0.0.1:7900/") .. "api/service/exchange_publickey"
    return Net.request("post", url, nil, "", 10, function(status, body, xhr)
        if status ~= 200 then
            if callback ~= nil then
                callback(false, { errcode = -1, reason = "HTTP " .. tostring(status), xhr = xhr })
            end
            return
        end
        local plain = JMForLua:decrypt(body)
        local ok, doc = pcall(json.decode, plain)
        if not ok or type(doc) ~= "table" or tonumber(doc.errcode) ~= 0 then
            if callback ~= nil then
                callback(false, { errcode = -2, reason = "bad response", plain = plain, xhr = xhr })
            end
            return
        end
        local n = 0
        local net = rawget(_G, "_PC_NET")
        if net ~= nil and net.register_keys ~= nil then
            n = tonumber(net.register_keys(doc.data)) or 0
        end
        if callback ~= nil then
            callback(n > 0, { errcode = 0, keys = n, raw = doc, xhr = xhr })
        end
    end)
end

-- ===== 6. HttpManager 兼容最低桩（原版完整模块由 CORE-06 的 Loader 加载接管）=====
HttpManager = HttpManager or {}
if rawget(HttpManager, "recordClickTask") == nil then
    function HttpManager:recordClickTask() end
end

return true
