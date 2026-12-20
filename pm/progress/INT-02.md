# 进度卡 · INT-02 · 回归测试套件

- agent: int-02　状态: 完成（review 待总头验收）

## 做了什么
- `pc_client/run_tests.py`（新）：一条命令串行跑 20 项全量自检（storage、cc、bus、net、third、role、skill、boot、fight、replay、meridian、task、map、ui、ui --panels A、ui/fight_demo、core/loader.py、lua_host.py、role_host.py、core/loop.py）；逐项打印 PASS/FAIL/耗时，汇总并写报告；`--only/--list/--report/--timeout` 可选；`PASS` = 退出码 0 且无 `RESULT: FAIL` 行，超时/非 0 ⇒ FAIL，任一失败整体 rc=1。
- 环境清理：串行执行；每个自启私服探针（net/boot/replay）执行前后检查 127.0.0.1:7900，发现残留 `fz_boot_server` 进程就 `taskkill`（只杀命令行含 fz_boot_server 的进程），跑完确认端口释放；清零前缀 `fz_task_/fz_replay_/fzjh_storage_probe_/fzjh_zip_import_/fzjh_v2_` 的残留/新增临时项。
- fixture 保护：replay 探针每次录制会重写 `pc_client/fixtures/*.json`（时间戳/会话钥变化）→ 套件在 replay 前快照内容+mtime ns、跑后原样还原（实测 6 个写回，跑完 fixtures 指纹与 claim 快照一致、git 干净）。
- `pc_client/tests/test_report.md`（新，每次覆盖）：汇总表 + 逐项名称/命令/结果/耗时/尾部关键输出 + 环境清理记录。

## 怎么跑
```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/run_tests.py                 # 20 项全量，~2.6 分钟，RESULT: PASS rc=0
D:/software/python/python pc_client/run_tests.py --only net boot # 调试子集
D:/software/python/python pc_client/run_tests.py --list
```
- 稳定性：连续 3 次全量 20/20 PASS（174.1s / 181.6s / 155.8s），无残留私服/临时目录/fixture 脏改。
- 失败路径自测：临时把 storage 项换成退出码 1 脚本 → `RESULT: FAIL` rc=1、报告标 **FAIL**；已还原并删除临时脚本。

## 未决 shim 缺口
- 无新增（未改公共 shim、未改 probes/core）。注：`probes/replay/run.py` 重录覆盖 fixtures 的副作用由 run_tests.py 快照还原兜住，未改探针本身；后续可按需让探针支持 `--no-record`。
