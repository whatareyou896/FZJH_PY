# pc_client/fixtures —— 启动链接口 fixture（CORE-07）

由 `D:/software/python/python pc_client/probes/replay/run.py` 录制/回放测试生成（`core/replay.py`）。

- 命名：`<seq>_<endpoint>.json`（seq 两位，按调用顺序：1 握手 → 2..5 闸门 → 6 下载）
- 字段：`seq/endpoint/method/url/status/headers/body/request_headers/request_body/recorded_at/seeded`
- 启动链 6 接口：`exchange_publickey`、`get_token`、`get_time`、`getWebConfig`、
  `get_partition_list2`、`download_user_file_2`
- `06_download_user_file_2.json` 的 `seeded: true`：本地私服空目录无存档（errcode=1）时，
  录制器用握手录到的 FZJH03 会话钥按服务端同一线格式合成含 `MINIMAL_ROLE_DATA` 的
  errcode=0 响应（内层 data 再加密一层），并重算响应头 `signature`；回放时同一条
  `JMForLua:decrypt` + `json.decode` + `DataBase:setRoleData` + `User:loadRole` 路径。
- 回放不依赖私服进程与网络：`ReplayNet` 的 `submit` 直接取 fixture，同步网络 API 抛错。
