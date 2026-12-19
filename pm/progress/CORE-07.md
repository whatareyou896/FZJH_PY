# CORE-07 · 日志 / 异常 / 录制回放 / 测试夹具（core-replay）

## 做了什么

- `pc_client/core/replay.py`（新）：
  - `FixtureStore`：`pc_client/fixtures/<seq>_<endpoint>.json` 读写 + 回放游标
  - `RecordingNet(NetRuntime)`：真实网络 + 把每次 submit→pop 的请求/响应录成 fixture
    （`seed_role`：私服无存档 errcode=1 时用录到的 FZJH03 会话钥合成同线格式的下载响应并重算签名，标 `seeded`）
  - `ReplayNet(NetRuntime)`：离线回放桥，`submit` 直接取 fixture；`request_sync/handshake/_do_request` 一律抛错
  - `StartupChainRunner`：Lua 经 `cc.XMLHttpRequest`/`Net.handshake`/`Net.request` 跑启动链
    （握手 → get_token/get_time/getWebConfig/get_partition_list2 → download_user_file_2 →
    DataBase:setRoleData → User:loadRole → Role 摘要），录制/回放共用同一段 Lua
  - `UndefinedGlobalGuard`：`_G.__index` 钩子，未定义全局首次告警 `[undef-global] key` +
    次数 + traceback，`snapshot/summary_dict/format_report/write_log`
  - `ReplayLogger` + `install_lua_log_bridge`：LogSystem/MainLogSystem 落 `pc_client/logs/`
- `pc_client/probes/replay/run.py`（新）：25 项断言 PASS、退出码 0
- `pc_client/fixtures/`：录/回放产物 6 个 fixture（+ README 说明），`pc_client/logs/`（被 ignore）

## 怎么跑

```bash
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/replay/run.py   # 25 项 PASS，退出码 0（自动拉起私服录制，随后断网回放）
```
覆盖：录制到达 Role（6 接口全 OK、fixture 6 个且命名规范）→ 停私服 + 阻断 socket.connect
回放同一路径拿到同 Role（served=6/misses=0/零网络调用/pending=0/atk 一致）→ 未定义全局告警
与汇总落盘 → LogSystem/MainLogSystem 进 `logs/logsystem.log` → `logs/replay.log`。

## 未决 shim 缺口
无（未改公共 shim；`logs/`、`saves/` 属 ownership ignore 目录）。
