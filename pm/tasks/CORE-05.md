# CORE-05 · 网络传输 + 加解密 + 签名 + 握手

- 波次：W2　估时：3.5 人日　可选：False
- 依赖：CORE-04
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/50_net.lua`
- `pc_client/core/net.py`

- `pc_client/probes/net/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- cc.XMLHttpRequest 的 Python 实现（open/setRequestHeader/send/readyState/status/responseText/onreadystatechange，线程池+主线程回调派发）
- JMForLua:encrypt/decrypt（JHHU02 固定钥 + FZJH03 会话钥）
- 响应头 time/nonce/signature 校验透传
- exchange_publickey 握手，DOMAIN 指向 http://127.0.0.1:7900/

## 验收

- 对 127.0.0.1:7900 跑通 get_time、exchange_publickey、getWebConfig、create_account 4 个接口
- 解密后的 JSON 能被 json.decode 且 errcode==0
- 并发 10 个请求不串回调

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/net/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 实现传输层：原版 apk_official_decrypted/assets/src/third/http/Request.lua 完全基于 cc.XMLHttpRequest:new()，src/app/extends/Http/BaseHttp.lua(420行) 负责加密与签名校验(getNouceAndSig)，src/app/extends/Http/Http.lua 负责重试与协程等待。写 shims/50_net.lua + core/net.py：(1) Python 实现 cc.XMLHttpRequest（requests，后台线程执行，结果回主线程触发 onreadystatechange，支持 timeout/responseType/status/responseText）；(2) JMForLua:encrypt/decrypt 复用 E:/PythonProject/fzjh_re/jhserver/fz_crypto.py 的容器（JHHU02 与每会话 FZJH03）；(3) 让 DOMAIN 指向 http://127.0.0.1:7900/；(4) 握手 exchange_publickey 拿到会话钥。验收 pc_client/probes/net/run.py（需先拉起私服：E:/PythonProject/fzjh_re/jhserver 的 start_local.sh 或 fz_boot_server.py --port 7900 --no-relay）打印 4 个接口的解密结果并退出码 0。只改 shims/50_net.lua 与 core/net.py。

## 收尾（照做）

1. `python pm/pm.py claim CORE-05 --agent <你的名字>`
2. 写 `pm/progress/CORE-05.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-05`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-05`
