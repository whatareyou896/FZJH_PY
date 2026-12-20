# UI-05F · 长尾界面·经济长尾（黑市 / 充值 / 兑换 / 物品详情）

## 做了什么

- `pc_client/ui/panels/black_store_panel.py`：黑市货架列表（id/itemId/name/price/priceUnit/count/discount）+ 元宝余额 + 详情；信号 `buy_requested(goods_id)` / `refresh_requested()`；`AssetIcons` 缺资源纯文本降级。
- `pc_client/ui/panels/pay_panel.py`：钱包余额（元宝 + 扩展字段）+ 官方充值档位（name/yuanbao/real_price/key）+ 详情；信号 `recharge_requested(key)` / `refresh_requested()`。
- `pc_client/ui/panels/exchange_panel.py`：活动兑换双表 —— 周年登录有礼 7 档（rid/day/state/reward）+ 每日充值奖励 15 档（date/is_received/reward）；信号 `claim_requested(rid)` / `charge_claim_requested(date)` / `refresh_requested()`。
- `pc_client/ui/panels/goods_info_panel.py`：物品详情弹窗（图标/名称/价格/描述/伤害力或保护力/武藏评分/属性列表）；信号 `detail_requested(goods_id)` / `close_requested()`。
- 4 面板构造均 `(role_handle=None, parent=None)`，复用 UI-01 widgets + asset_icon；无动效；未改 `panels/__init__.py`、`probes/ui/run.py`、`run_tests.py`、widgets/theme/main_window/shims 及他人面板。
- `pc_client/probes/ui/lt_f_economy.py`（offscreen + BootRuntime `TemporaryDirectory` saves + 静默 Lua print；51 项断言 / 辅助仅 `[辅助]`）：
  1. 黑市：`black_market_store`（10 件真商品）→ `buy_black_goods`（FZJH03 加密 JSON 上行）钱包元宝实扣 == 商品价（-120）、响应 `goodsList` 经原版 `GoodsHelper:fromNetworkGrantGoods` 真实入包（+1）、同 `client_trans_id` 幂等重放不再扣款；本地 Store 模型仅 `[辅助]`。
  2. 充值：`get_yuanbao`（`User:setRoleAttr` 写回角色属性）+ `get_applestore_list`（OPEN 4 档）→ `check_pay_sign` 真实发放元宝（+100）→ 重查 `get_yuanbao` 三方余额一致（端点 / wallet.json / 角色属性）。
  3. 兑换：`get_anniversary_login_list`（7 档）+ `get_anniversary_reward_list`（15 档）→ `get_anniversary_login_reward`（按原版模型回调 `addItemCount(id,num)` 真实入包 0→1，重查状态 1→2，重复领取 errcode 1）→ `get_anniversary_reward`（data[date]=0，重查 1→2）。`AnniversaryLoginReward` 模型回调链依赖 YXHelper，真实请求走 `Net.request`（模型 require 仅 `[辅助]`）。
  4. 物品详情：`get_goods/300161` + `GoodsHelper:getGoodsResClass` 对拍 → `Item:getItemByKey` → `ItemDescInfo:getNormalWeaponDescInfo`（伤害 150 / 6 条属性 / 【硬度】）；`300195` → `getArmorDescInfo`（保护力 50 / 武藏评分 220）；关闭按钮发信号并隐藏。
- 网络守卫仅放行 127.0.0.1/::1/localhost，正面测官方 119.23.215.99:9529 拦截（先阻断后抛错，运行期拦截 0、连接目标全为本机）；运行前按字节快照、finally 还原 `wallet.json` / `items_state.json` / `action_festival_state.json` / `shop_store_state.json`（角色 state 目录 + jhserver 根级 legacy 候选，含新建残留清理）。

## 怎么跑

`D:/software/python/python pc_client/probes/ui/lt_f_economy.py` → rc=0，两轮 `RESULT: PASS（51 项通过 / 0 项失败）` 输出逐字节一致；跑后钱包元宝恢复基线 3230、anniv `login_got={}`、根级无残留、7900 自启自停、无临时目录/锁。

## 未决 shim 缺口

本卡未改 shim；`pm.py shims` 0 条 PENDING（10/10 done），无新增缺口。
