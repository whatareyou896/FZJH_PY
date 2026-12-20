# MOD-09 进度 · mod-09（2026-12-20 返工后）

## 返工说明（针对 08:07 reject）
总头打回：旧版签到/购买只做「私服契约源码 grep + 客户端方法存在性」检查，未在 headless 跑真实行为；
商城购买还是 GoodsHelper 直接发奖 + 手调私有 `__updateCurrency(-100)`，无法证明「货币实扣+入包」。
本版按要求改为 **起私服 7900（复用 `probes/biwu/run.py` 的 LocalServer 模式）跑真实端点往返**：

- **真实购买 1 例**：GM 充值 → `black_market_store` 取真商品 → `buy_black_goods`（Net.request 真实 HTTP +
  签名 + FZJH03 加密往返，唯一 `client_trans_id`）→ 断言服务端钱包元宝实扣（wallet.json 前后差 == 商品价）
  + 按响应 `goodsList` 走客户端原版 `GoodsHelper:fromNetworkGrantGoods` 真入包（背包 +1）+ 重复交易回放不重复扣款。
- **真实签到 1 例**：`get_login_reward_list` 选可领档 → `get_login_reward` 端点往返 → 响应 `reward` 经
  `fromNetworkGrantGoods` 真入账 + 二次列表断言 state **1→2**。
- **元旦登录 2→5**：`get_login_yuandan_info` → `set_login_yuandan_reward` 端点往返 → `key/value` 真入账 +
  状态 **2→5**（REWARD_STATE 1未开始/2未领取/3补领/5已领取）。
- **grep 类降为辅助**：契约 grep / 方法存在性改走 `aux()`（前缀 `[辅助]`，不计失败、不影响 rc），
  退出码只由真实行为断言决定。
- 邮件附件 `receiveReward`、钱包 `addAttr` 保留原版模型真实断言。
- 网络守卫（同 biwu）：白名单仅 127.0.0.1/::1/localhost，运行期 0 次官方连接。
- 状态文件 `wallet.json` / `items_state.json` / `action_festival_state.json` / `shop_store_state.json` 跑前快照、
  跑后恢复（`snapshot_states`/`restore_states`），可重复、不污染共享账。

## 怎么跑
- `D:/software/python/python pc_client/probes/activity/run.py`
  → **RESULT: PASS（27 项核心断言通过 / 0 失败；辅助 11 项），rc=0，两轮连跑均 PASS**
- 关键实测输出：
  - 购买：元宝 3300→3180（-120），背包 qiannengdan 0→1，重复交易不重复扣；
  - 签到：rid=101 mianju1173×2，背包 0→2，state 1→2；
  - 元旦：qiannengdan 背包 1→2，state 2→5；
  - 连接目标仅 ['127.0.0.1']（共 13 次 connect）。

## 交付物（owns）
- 改 `pc_client/probes/activity/run.py`（返工版，真实端点往返）。
- `pc_client/shims/requests/mod_activity.lua` 未改（4 项缺口仍是运行时兜底，探针内 LogSystem/PopText/SetTime 已处理）。
- 未改公共 shim / 其他卡产物；只写自己的 owned path `probes/activity/**`。
- 辅助 grep 项均 OK；核心行为断言全部由真实私服往返驱动，不再依赖源码字符串。
