# 进度卡 · CORE-05 · 网络传输 + 加解密 + 签名 + 握手

- agent: core　状态: 完成
- 相关文件：`shims/50_net.lua`（重写）、`core/net.py`（新）、`probes/net/run.py`（新）

## 做了什么

1. **`core/net.py`（Python 传输 + 容器 + 校验）**：
   - HTTP 用 `requests` 线程池（`ThreadPoolExecutor(prefix='pc-http')`，每线程 Session 且 `trust_env=False` 直连 127.0.0.1），只把结果放进队列；不碰 Lua（lupa 非线程安全）。
   - 注入 Lua 桥 `_PC_NET`：`submit/pop/cancel/jm_encrypt/jm_decrypt/register_keys/verify_signature/stats/reset`。
   - JMForLua 容器复用 `jhserver/fz_crypto.py` 语义（AES-256-CBC + '0' 填充，ASCII hex）：
     `JHHU02` 固定钥（默认/存档/握手）、`FZJH02`、`FZJH03` 会话钥（握手 `register_keys` 登记；key 是 32 个 ASCII 字符直接作 AES key，与私服 `ensure_session_key` 一致）。
   - `verify_signature`：`md5(time & "&" & nonce & "&" & response & "&" & T_TOKEN)`（原版 BaseHttp 同式）。
   - `handshake()` Python 同步辅助 + `request_sync()`。
2. **`shims/50_net.lua`（真实化）**：
   - `PC_NET_ROOT="http://127.0.0.1:7900/"`、`DOMAIN=PC_NET_ROOT.."api/v5/"`；`T_TOKEN` 默认空。
   - 全局 `json`：40_storage 的空桩换成原版 `third.json.json`（`_version` 检测；幂等，可重装）。
   - `JMForLua:encrypt/decrypt` 改走 `_PC_NET`（无桥时回退 40_storage 的 ST.jm_*）。
   - `cc.XMLHttpRequest`：`new/open/setRequestHeader/send/getAllResponseHeaders/registerScriptHandler/onreadystatechange/abort/release` + `readyState/status/response/responseText/responseType/timeout`；常量 rawset 0..4。
   - 主线程 pump：挂在 `_PC_CC` 每帧调度，`pop()` 结果回调 Lua；空闲自动 `unschedule`（不残留调度任务）；无 `_PC_NET` 时下一帧 status=0 失败回调不挂死。
   - `Net` 辅助：`parse_headers/verify_signature/is_signature_exempt/request/handshake/decode_response`。
   - 保留 `HttpManager.recordClickTask` 最低桩（完整原版 HttpManager 归 CORE-06）。
3. **`probes/net/run.py`**：47 项自检 PASS（自动拉起/复用 `jhserver --port 7900 --no-relay`）。

## 怎么跑

- `D:/software/python/python pc_client/probes/net/run.py` → 通过 47 项，RESULT: PASS（约 2-4s；私服没开会自动拉起，跑完关闭）
- 实测 4 接口（私服 127.0.0.1:7900）：
  - `get_time` → 200 / errcode=0 / data.time 数字（FZJH03 解密 + json.decode）
  - `get_token`（附带取 T_TOKEN）→ 200 / errcode=0 / 32 位 token
  - `getWebConfig` → 200 / errcode=0 / data.PackageChecklist 存在（签名豁免）
  - `create_account`（POST header userid=-1）→ 200 / errcode=0 / data.userid=783783；响应头 time/nonce/signature 用 T_TOKEN 校验通过，错误 token 不通过；userid=-3 + FZJH03 加密 body 也通过
  - 并发 10 个 XHR 全部回调、URL `?probe=i` 与闭包 tag 一一对应、worker 为 `pc-http-*` 非主线程、结束后 inflight/pending=0、`_PC_CC.pending()==0`
  - 原版 `third.http.Request:create()` 经 XHR 跑通 get_time
- 全套回归（改后）：loader 14/14、lua_host 与基线逐字节一致、role_host 9/9、storage PASS、cc 41/41、bus 67/67、loop PASS。

## 未决 / 交给下游

- **CORE-06**：`DOMAIN` 现由 50_net 直接给 `http://127.0.0.1:7900/api/v5/`；若原版 BaseHttp 加载，其 `init()` 会按 `Game:getDomain().."api/v5/"` 重算 → 让 `Game:getDomain()` 返回 `http://127.0.0.1:7900/`。
- **初始化顺序**：`Storage.attach(L)` 会重载 40_storage.lua（把 json 换回空桩、JMForLua 换回 ST 版）→ 必须在 `Storage.attach` **之后** `NetRuntime(L)`（attach 会自动 `_PC_NET_SHIM.reinstall()` 重装 json/JMForLua）；若反序，重调 `net.attach(L)` 即可。
- **json 归属**：全局 `json` 真实现目前在 50_net.lua 里装（40_storage 的桩被它盖掉）；CORE-03 已把真库挂 `third.json`，后续若 40_storage 改成 `json = json or stub` 可去掉本层覆盖（无副作用）。
- `DOMAIN` 常量：本卡交付为 `http://127.0.0.1:7900/api/v5/`（含 `/api/v5/`，与 HttpManager 的 `DOMAIN.."get_time"` 拼接一致）。
