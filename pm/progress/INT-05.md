# INT-05 · 探针公共 harness 收敛（_common.py）+ 去硬编码默认路径（R16）

- 状态：重构完成，全量回归通过，待总头 accept。

## 做了什么

- 新增 `pc_client/probes/_common.py`：FAILS/OKS、`chk`/`sec`（输出文案不变）、`read_contract(name)`、
  `port_open`/`wait_port_free`、`LocalServer` 唯一实现（支持 port 与 no_snapshot / reuse_suffix /
  fullwidth_secs / log_tail_on_fail，分别保留各探针既有命令参数与输出文案）。
- 迁移 6 探针 `activity/biwu/boot/homeland/net/replay/run.py`：删除各自 `LocalServer`、`chk`、`sec`、
  `_port_open`、`FAILS`/`OKS`（activity/homeland 另删 `read_contract`），统一
  `from _common import ...`；net 显式传参保持仅 `--no-relay` 与「(already running)」/全角秒数文案。
  输出与断言数不变：net 47、boot 13、replay 25、biwu 29、activity 27+11 辅助、homeland 26。
- 去硬编码默认路径：`bootstrap.lua:19` 去掉 `"E:/PythonProject/fzjh_re/pc_client"` 兜底（改用
  PC_CLIENT_DIR/明确报错）；`shims/00_env.lua:114` 去掉 PC_ROOT 硬编码兜底（PC_ROOT 推导或报错）；
  `probes/fight/run.py:43`、`probes/ui/fight_demo.py:52` 的 `package.path` 改由 `__file__` 推导
  `probes/?.lua`。

## 怎么跑 / 验收结果

- 全量：`D:/software/python/python pc_client/run_tests.py` → **27/27 PASS，rc=0，232.51s**；
  `pc_client/tests/test_report.md` 27 行 PASS。
- 硬编码：`grep -rn "E:/PythonProject"` 在 owned 范围（probes/ + bootstrap.lua + 00_env.lua）= **0**。
  全 pc_client 另剩 4 行均在非 owned：`core/loader.py:23` docstring 示例、`assets_extract/run.py:33`
  注释、`packaging/dist/FZJHClient/_internal/{bootstrap.lua,shims/00_env.lua}` 旧构建副本（gitignore 生成物）。
- `grep "class LocalServer" pc_client` = **2**：`probes/_common.py` + `core/e2e.py`（INT-01 已验收文件，
  不在本卡 owned_paths，未越界修改；若须严格=1，需总头扩权 core/e2e.py 改用 `from probes._common import LocalServer`）。
- 任意 cwd：在 `E:/` 下运行 `pc_client/core/loader.py` → PASS rc=0（7/7 shim、14/14 全局）；
  `00_env.lua` 从非仓库 cwd dofile 正确推导 `PC_CLIENT_DIR/PC_ROOT`（无硬编码）。

## 未决 shim 缺口

- 本卡未改公共 shim；剩余 3 条 PENDING（mod_biwu/mod_meridian/mod_fight）由 CORE-08 合并处理中。
