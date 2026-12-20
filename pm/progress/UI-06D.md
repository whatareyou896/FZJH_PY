# UI-06D 进度卡（ui-06d）

## 做了什么
- `ui/panel_wiring_lt.py`（新）：`wire_longtail(win, host)` 被 UI-06B 的 `wire_all` 末尾 hook 调起。
  把 UI-05A–H 的 35 个长尾面板核心信号接到 GameHost 原版模型/本地等价动作：
  A 神兵装备→final_attr(atk)、自创 ZhaoCreator、拳脚 setAccpoint、练功 LianGong/XiuLian；
  B 家园买地 DiQiModel:getDiQi、装修 HouseSkin、食盒 FurnitureModel:dinner；
  C 比武/论剑/PVP 用原版角色属性写回等价动作 + [展示-网络]（真实 7900 往返由 lt_c_pvp 覆盖）；
  D 建图 ChallengeMapBuilder、梦境 DreamSystem、传承 nextRole、师门 setGbpoint、科举读表；
  E 图鉴/棋盘/赌坊货币/小游戏；F 黑市等价实扣+入包、充值/兑换/详情 + [展示-网络]（真实由 lt_f_economy 覆盖）；
  G 声望/亲密/称号/皮肤写回；H 8 个次要弹窗确定/取消（含角色属性写回）。
  每条真实动作追加 `host.wiring_actions`(panel/action/detail)，接不了的入口追加 `host.wiring_display` [展示]。
- `probes/ui/lt_gui_longtail.py`（新）：offscreen 本地档 GameHost（不启私服、不连 7900），
  51 面板注册 + 35 长尾逐个 show 不崩；A–H 每组多项真实动作断言 + 逐屏 wired/display 清单；
  socket 守卫白名单仅 127.0.0.1；两轮一致。

## 怎么跑（自检 rc=0）
- `D:/software/python/python pc_client/probes/ui/lt_gui_longtail.py` → RESULT: PASS（128 项，两轮一致，无任何 socket 连接）
- 不回归（全 PASS）：lt_gui_panels 77 项；`run.py --panels all` 11 组/370 项；`--panels A`；fight_demo 24 项。

## 踩坑（已解决）
- `_fallback_local()` 不包 RoleHandle → 探针手动 `RoleHandle(host.b, host.role)` 补挂。
- `L.eval` 不能跑 `local ...; return` 语句块（unexpected symbol near 'local'）→ 新增 `_exec`(=L.execute)，`_num` 先 eval 后 execute。
- 详情串整数 using `%d` 避免 `0.0→1.0` 与断言不符；家园回填文案带 `dq_` 前缀。

## 未决 shim 缺口
- 无新增公共 shim 缺口（`pm.py shims` 保持 0 PENDING）。
- C/F 的真实 7900 往返本卡按端口纪律用本地等价动作 + [展示-网络] 标注，不假装；真实端点由 lt_c_pvp/lt_f_economy 覆盖。
