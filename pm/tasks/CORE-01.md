# CORE-01 · 存档持久化 / DataBase 真实化

- 波次：W1　估时：2 人日　可选：False
- 依赖：CORE-00
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/shims/40_storage.lua`
- `pc_client/core/storage.py`

- `pc_client/probes/storage/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 真实 DataBase 读写（JSON 落盘 saves/<userid>.json）
- JMForLua:encrypt/decrypt（复用 jhserver/fz_crypto.py 的 JHHU02 容器）
- cc.UserDefault shim（getStringForKey/setStringForKey/flush）
- 支持导入 fzjh_save_*.zip

## 验收

- User:save() -> 重开进程 -> User:load() -> User:loadRole() 往返全字段相等
- 能解析 fzjh_re 下一个真实存档 zip 并得到 Role 对象（final_attr('atk') 为合理数）

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/storage/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 实现真实存档层：读原版 apk_official_decrypted/assets/src/app/DataBase.lua(288行)、src/app/models/user/User.lua(555行) 与 extends/tableToString.lua，写 shims/40_storage.lua 与 core/storage.py，使 DataBase:getData/setData、luaTableEncode/Decode、JMForLua:encrypt/decrypt、cc.UserDefault 在 Python 侧真实落地（落盘 JSON，目录 pc_client/saves/）。加密容器格式复用 E:/PythonProject/fzjh_re/jhserver/fz_crypto.py。再写 pc_client/probes/storage/run.py 做 save->load->loadRole 往返断言并打印校验结果，退出码 0 为通过。只改 pc_client/shims/40_storage.lua 与 pc_client/core/storage.py（可新增 probes/storage/）。

## 收尾（照做）

1. `python pm/pm.py claim CORE-01 --agent <你的名字>`
2. 写 `pm/progress/CORE-01.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-01`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-01`
