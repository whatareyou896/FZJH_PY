# CORE-06 · 启动/登录链打通（headless 进游戏）

- 波次：W2　估时：5 人日　可选：False
- 依赖：CORE-01, CORE-02, CORE-03, CORE-04, CORE-05
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/core/boot.py`
- `pc_client/shims/**`

- `pc_client/probes/boot/**`
> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- core/boot.py：config.lua -> MyApp:run -> MainLayer/ControllLayer -> 启动闸门(checkUpdate/getMd5List/getWebConfig/get_partition_list2/get_token/get_time) -> download_user_file_2 -> User:loadRole -> 角色就绪
- 启动日志与失败定位（缺哪个全局/shim）

## 验收

- 一条命令从空目录启动到拿到 Role 并打印 final_attr('atk')、lv、name，退出码 0
- 连续跑 3 次无随机崩溃
- 未实现 shim 自动汇总到 reports/shim_gaps.md

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/boot/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 打通 headless 启动链：读 apk_official_decrypted/assets/src/main.lua、config.lua、app/MyApp.lua、app/views/layer/MainLayer.lua 与 ControllLayer.lua、app/views/UpdateLayer.lua（看启动闸门接口顺序），以及 E:/PythonProject/fzjh_re/jhserver/boot_templates/ 与 fz_boot_server.py 头部注释的握手记录。写 core/boot.py + 补齐 shim，使：启动 -> 私服 127.0.0.1:7900 握手 -> 下载存档 -> User:loadRole -> Role 就绪 可一条命令完成。把过程中缺的 shim 记到 reports/shim_gaps.md。验收 pc_client/probes/boot/run.py（先起私服）打印角色摘要并退出码 0，连跑 3 次稳。只改 core/boot.py 与 shims/ 下自己的文件。

## 收尾（照做）

1. `python pm/pm.py claim CORE-06 --agent <你的名字>`
2. 写 `pm/progress/CORE-06.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit CORE-06`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept CORE-06`
