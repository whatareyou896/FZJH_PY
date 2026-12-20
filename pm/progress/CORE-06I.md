# CORE-06I 进度卡 · boot download_role 二次解密热修

## 做了什么
- 仅改 `pc_client/core/boot.py` 的 `download_role()`：当 `doc['data']` 为 str 且以
  `465a4a483033`（hex("FZJH03")，即 JHHU02/FZJH03 二次加密容器头）开头时，先
  `net.decrypt(data)` 再 `json.loads`；明文 str / 已是 list 保持原兼容（对齐
  `core/e2e.py login_download()` 的正确写法）。修复真实私服重启下载必崩的 JSONDecodeError。

## 怎么跑
- `D:/software/python/python pc_client/probes/boot/run.py` → PASS（13 项），rc=0。
  其中"download_user_file_2 下发角色档"走修复后的 boot.download_role。
- `D:/software/python/python pc_client/core/e2e.py` → PASS（21 项），rc=0。
  真实两次重启下载：money=77777 / items / skills 三方一致。
- 独立单测：登记 FZJH03 会话钥后用真实 `net.encrypt` 构造密文 data，验证
  download_role 对「密文 FZJH03 / 明文 str / list」三分支均正确解析（全 PASS）。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。

## 备注
- 越界干净：own=1（仅 boot.py），violations=0，无并发干扰。
- verify 配置为 boot probe（13 项）；e2e 21 项另行回归通过。
