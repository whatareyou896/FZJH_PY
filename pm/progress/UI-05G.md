# UI-05G 进度卡 · 长尾界面·社交与系统（排行/社区/引导/称号外观）

## 做了什么
- 4 个自包含面板（构造 `(role_handle=None,parent=None)`，复用 UI-01 widgets + asset_icon 降级，信号/数据分离，无动效）：
  - `ranking_panel.py`：榜单 3 类 + 我的声望 + 刷新信号
  - `community_panel.py`：频道 3 类 + 聊天消息 + 亲密度 + 发送信号
  - `guide_panel.py`：引导组 + 进度 + 查看信号
  - `title_skin_panel.py`：称号列表 + 装备状态 + 皮肤 + 装备/切换信号
- `probes/ui/lt_g_misc.py`：复用 `_common.chk/sec/read_contract`（QA①）；offscreen + BootRuntime + TemporaryDirectory；
  4 屏各 ≥3 断言，全部具体值/写回读回（QA② 禁恒真），grep 仅 [辅助]。

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_g_misc.py` → PASS（24 项 / 0 失败），rc=0；两轮断言行完全一致。
- 核心真实行为（非恒真）：① 角色声望 setAttr→getAttr 写回读回 0→77 + 刷新信号；
  ② 角色亲密度写回读回 0→33 + 发送信号 + ChatModel 可 require；
  ③ 引导配置 9 组 + GuideSystem create/setRole/init 真实实例进度读回（合法空态）+ 查看信号；
  ④ 称号资源表 312 项 + RoleExtraTitleSystem addTitle→containsTitle 写回读回（false→true）
     + HouseSkin setSkinId→getSkinId 写回读回（skin_g_test）+ 切换皮肤信号。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。排行/社区无独立运行时 model，QA① 按「角色声望/亲密度真实写回读回」降级，
  未走私服端点（避开并发端口争用），私服 social_family 契约存在性标 [辅助]；
  引导无已完成任务（合法空态），走真实 GuideSystem 实例读进度。

## 备注
- 越界干净：own=5（正好 5 个 owned 文件），violations=0；UI-05F 的 4 文件正确归 others。
- QA③ 满足：TemporaryDirectory 隔离 saves，未写 jhserver/data/**。QA② 称号/外观写回读回已验证。
