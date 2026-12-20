# UI-05C · 长尾界面·比武 PVP（比武 / 论剑 / 匹配战报）

## 做了什么

- `pc_client/ui/panels/biwu_panel.py`：上台/发起挑战/上报结果/领奖 4 信号（`join_requested` / `challenge_requested` / `report_requested` / `reward_requested`）+ 状态（台上/人气/回合/连胜/fid）、对手整档 RichText、奖励列表、结果回填；`AssetIcons` 缺资源纯文本降级。
- `pc_client/ui/panels/lunjian_panel.py`：论剑人气榜列表 + 摘要（本周人气/名次）、奖励预览 RichText、我的奖励列表、论剑战报/统计列表；4 信号（`refresh_requested(type)` / `notice_requested` / `reward_info_requested` / `record_requested(key)`）。
- `pc_client/ui/panels/pvp_match_panel.py`：匹配列表（rid/name/players/state）+ 战报列表（id/title/result）+ 详情；`verify_requested` / `match_requested(rid)` / `replay_requested(report_id)`。
- 3 面板构造均为 `(role_handle=None, parent=None)`，复用 UI-01 widgets / asset_icon；无动效；未改 `panels/__init__.py`、`probes/ui/run.py`、`run_tests.py`、widgets/theme/main_window/shims。
- `pc_client/probes/ui/lt_c_pvp.py`（offscreen + BootRuntime TemporaryDirectory saves + 静默 Lua print）：
  1. 比武：socket 守卫（仅本机，官方 119.23.215.99:9529 拦截测试）→ 握手 → 面板按钮触发真实 `Net.request` 往返：`join_fight2`（fid>0）→ `fight2/4`（对手 name/lv/fight_id/win_points）→ `report_fight_result2`（FZJH03 加密 JSON 上行，win 后 current_cnt=1/win_times=1/win_points>0，10s 同 fid+result 重报幂等）→ `get_fight_reward_list` + `get_fight_reward`（reward_list 非空回填）。
  2. 论剑：`get_fight_board/2`（10 行榜单+摘要）、`get_fight_reward_notice`（宗师/高手/新秀分组）、`get_fight_reward_list`、`add_record/lunjian_50_0`（回读 biwu_state.lunjian_records 计数 +1）、`get_fight_msg2`（6 条战报）。
  3. 匹配/战报：`pvp_roleData_verify` 加密往返（verify=1）；pvp1 `PVPRoom:addData/takeData/hasZhao` 真模型状态变化（2→3 条招式流）；`ReplayPVPBattleRunner:create` 真模型构造。
- 模型可用性自判：`BiWu` 模型内部 HttpManagerEx/BaseHttp 依赖 `YXHelper` 在 headless 不可用（同 MOD-08），故真实往返统一走 `Net.request` 打 biwu.py 端点，BiWu 仅 require/init 标 `[辅助]`；pvp1 PVPRoom/PVPClient、ReplayPVPBattleRunner 本地可用。运行前快照并 finally 还原 `biwu_state.json` / `misc_extra_state.json`（角色状态 state 目录 + jhserver 根级 mixed account 文件，含新建文件清理），免污染共享账。

## 怎么跑

`D:/software/python/python pc_client/probes/ui/lt_c_pvp.py`（rc=0；两轮 `RESULT: PASS（39 项通过 / 0 项失败）` 输出逐字节一致；7900 自启自停、无残留状态/临时目录）。

## 未决 shim 缺口

本卡未改 shim；`pm.py shims` 0 条 PENDING，无新增缺口。
