# CORE-06I · boot 热修：download_role 二次解密 download_user_file_2（JHHU02）

- 波次：W5　估时：0.2 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/core/boot.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- core/boot.py download_role() 对 data 的 JHHU02 密文串（465a4a483033...）先 net.decrypt 再 json.loads；明文/已是列表时保持原兼容
- 回归：probes/boot/run.py 13 项 + core/e2e.py 21 项（真实重启下载）全 PASS

## 验收

- probes/boot/run.py PASS（13 项）
- core/e2e.py PASS（21 项，真实两次重启下载角色）
- download_role 对 JHHU02 二次加密与明文两种 data 都能解析

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/boot/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client/core/boot.py 修 download_role()：真实私服 download_user_file_2 响应外层 net.decrypt 后，doc["data"] 仍是 JHHU02/FZJH03 二次加密串（以 465a4a483033 开头，即 hex("FZJH03")），当前直接 json.loads(doc["data"]) 会 JSONDecodeError。修法：若 data 是 str 且以 465a4a483033 开头则再 net.decrypt(data) 后 json.loads；否则维持现状（str 直接 loads / list 直接用）。参考 pc_client/core/e2e.py login_download() 的正确写法。只改 pc_client/core/boot.py，改完跑 D:/software/python/python pc_client/probes/boot/run.py 与 D:/software/python/python pc_client/core/e2e.py 均 rc=0。

## 总头检视备注

- 2026-12-20 10:05 总头开卡（R18）：INT-01 联调发现 boot.py:download_role 未对 JHHU02 二次加密 data 再解密，真实私服路径必崩（e2e 已用正确逻辑验证 21 项 PASS）。

## 收尾（照做）

1. `python pm/pm.py claim CORE-06I --agent <你的名字>`
2. 写 `pm/progress/CORE-06I.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-06I`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
