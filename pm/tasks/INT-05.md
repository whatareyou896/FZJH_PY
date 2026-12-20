# INT-05 · 重构：探针公共 harness 收敛（_common.py）+ 去除硬编码默认路径（R16）

- 波次：W5　估时：1.0 人日　可选：False
- 依赖：UI-03H
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/**`
- `pc_client/shims/00_env.lua`
- `pc_client/bootstrap.lua`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 新增 pc_client/probes/_common.py：LocalServer（可指定端口）、port_open/wait_port_free、chk/sec/读契约辅助
- 6-7 份重复 class LocalServer 与重复 chk 定义迁移为 from _common import ...（保持各探针退出码/输出格式不变）
- 去 4 处硬编码默认路径：bootstrap.lua:19、shims/00_env.lua:114、probes/fight/run.py:43、probes/ui/fight_demo.py:52 → 由文件位置/PC_CLIENT_DIR 推导

## 验收

- run_tests.py 全量 PASS rc=0（行为零回归）
- grep -c "class LocalServer" pc_client → 1（_common.py）；grep -rn "E:/PythonProject" pc_client --include=*.py --include=*.lua 无硬编码默认路径
- 任意工作目录（非 E:/PythonProject/fzjh_re 下）运行 pc_client/core/loader.py 仍 PASS

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/run_tests.py`

## 给这个 agent 的指令

依据 QA 审计 P1④/R16：在 E:/PythonProject/fzjh_re/pc_client 新增 probes/_common.py（提供 LocalServer/port_open/chk/sec/read_contract 等公共件，路径由 __file__ 推导），然后把 probes/{activity,biwu,boot,homeland,net,replay}/run.py 中的重复 LocalServer 与重复 chk/sec 定义迁移复用（输出文案与断言数保持不变，只允许等价重构；不得改断言语义/减少断言）；同时去掉硬编码 E:/PythonProject/fzjh_re 默认路径（bootstrap.lua:19、shims/00_env.lua:114、probes/fight/run.py:43、probes/ui/fight_demo.py:52），统一走模块位置/环境变量推导。注意 probes/ui/run.py 归 UI-03H 已修，不要改它。验收：run_tests.py 全量 PASS rc=0 + 上述 grep 断言 + 换 cwd 运行 loader PASS。

## 总头检视备注

- 2026-12-20 10:15 总头依据 QA 审计 P1④/R16 开卡（R21）：复制劣化实测 LocalServer 7 份、chk 17 文件、except Exception 109 处。依赖 UI-03H（均触及 probes 树避免所有权重叠）。

## 收尾（照做）

1. `python pm/pm.py claim INT-05 --agent <你的名字>`
2. 写 `pm/progress/INT-05.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-05`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
