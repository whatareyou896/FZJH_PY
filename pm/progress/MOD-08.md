# MOD-08 · 比武/PVP/论剑（headless）进度

## 做了什么
- 新增 `pc_client/probes/biwu/run.py`：29 项自检全 PASS（rc=0，三轮稳定）。
- **网络守卫**：探针开头 patch `socket.socket.connect` / `socket.create_connection`，白名单仅 127.0.0.1/::1/localhost；任何非本机连接立即抛错并记录。正面测试守卫对官方 IP 主动抛错。全程 connect 目标只有 `127.0.0.1`（8 次），绝不拨 119.23.215.99:9529。
- **完整链路**（经 BootRuntime 装配 + 握手 + 私服 7900）：`join_fight2` 上台（fid=500003）→ `fight2/4` 发起挑战（匹配对手「于常」lv100 整档，含 skills/items/equips）→ 复用 MOD-06 `headless_fight` 跑完一轮（954 帧 / 2313 事件 / LOSE）→ `report_fight_result2` 上报（HTTP 200 / errcode=0 / renqi/current_cnt 字段齐）+ 10s 幂等重报验证 → 领奖端点（`get_fight_reward_list` / `get_fight_reward`）。
- **签名/加密走 50_net 既有机制**：所有端点经 `Net.request`（CORE-05 的 _PC_NET 桥 + JMForLua JHHU02/FZJH03 会话钥 + 响应签名校验），非自造 HTTP。
- **ReplayBattle 回放桩**：`ReplayPVPBattleRunner` require 成功、有 create/runReplayBattle 方法；同 seed=42 两次战斗逐帧 qi 轨迹哈希一致（可复现）。
- 缺口登记 `pc_client/shims/requests/mod_biwu.lua`（同步 `pm/shim_requests/`）。

## 怎么跑
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/biwu/run.py
# RESULT: PASS (29 OK, 0 FAIL)，rc=0
```
私服 7900 已开则复用、未开自动拉起（`--no-relay --no-snapshot`），跑完关闭自己拉起的进程。

## 未决 shim 缺口（PENDING，探针内本地兜底不阻塞）
- `Layer/PartUI/PartUI.lua`（app.Resource:loadUI → BiWu.lua 顶部 require）；
- `HttpManager.isNeedNewEncript` 桩 + `upload_acquisition_log` 的 mixed-key json.encode 清洗（BaseHttp.lua:200/236）；
- `_G.LogSystem` 全局注入（建议 boot.py，同 Observable 类）；
- `PopText` / `PopYuanBaoBuyItemLayer` 静默层（Definition.lua:666 覆盖问题，MOD-04 同类）。

## 说明
- 走 `Net.request` 直连端点而非 `BiWu:sendBiWu*` 方法链：后者依赖上述 UI 真机对象方法（无头崩），前者同样走 50_net 的签名/加密机制，且端点与原版 HttpManager 完全一致（DOMAIN.."join_fight2"/"fight2/4"/"report_fight_result2"/"get_fight_reward"）。
- 领奖为一次性（is_get='Y' 后拒绝，跨周 _roll 重置）；当前运行期 state 已领取，自检按「成功或幂等拒绝」双路径验收，端点可达性与幂等防重均被覆盖。未修改共享 state 文件。
- 私服 `_force_offline_pvp` 把角色 `_flags["PVP战斗状态"]` 钉死「离线模式」，BaseMap.lua:1103 据此不拨官方；本探针另加 socket 守卫双保险。
- 全程只写自己的两个 owned_paths，未碰只读区/公共 shim/其他卡产物。
