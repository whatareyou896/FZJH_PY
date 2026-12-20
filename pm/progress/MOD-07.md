# MOD-07 进度卡 · 家园系统（headless）

## 做了什么
产出 `pc_client/probes/homeland/run.py`（26 项断言，全 PASS）+ `pc_client/shims/requests/mod_homeland.lua`。
三个核心操作均为**真实模型/端点行为断言**（非 grep，非手调私有方法）：
- **买地**：`get_land_store_list` → `bidding_land`（FZJH03 加密往返，errcode 0，银票实扣 remove_point）→ 售地表 point 前后差 == 扣票数 → 真实模型 `DiQiModel:getDiQi` 地契入包（+1）且登记进 `HomelandAttr.dq`。
- **摆家具**：`Role:setHomelandAttr("fq",{mid})` 建家 → `get_user_map` 生成卧室 fb319_04 → `putin_furniture`（errcode 0，响应 furn_info 含真 fid/jjId/itype）→ 回读 `get_user_map` 账本确有 jjId=zhuozi001 记录。
- **派仆人**：`add_employee` 雇管家（push_data 忠诚 lv5）+ 仆人（errcode 0，下发真 rwId）→ `update_employee_extra` 派工 → `get_employee_data` 回读 stay_room_time 落盘一致。
- 辅助（不计失败）：门客/生活/派遣模型 require、`FurnitureModel:dinner` 真方法、私服 3 契约端点 grep。
- 网络守卫：socket 白名单仅本机，3 次运行零官方连接；运行期 state 全快照 + finally 还原（3 连跑数值一致、文件字节不变）。

## 怎么跑
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/probes/homeland/run.py
```
复用 `probes/biwu/run.py` 的 LocalServer 模式（专属端口 7917 已开则复用，未开临时拉起后关闭），未拷 LocalServer/chk 到别处、无写死 E:/ 绝对路径（用 PC_CLIENT/ROOT 推导）。
解释器必须 `D:/software/python/python`（含 cryptography/lupa）。
验收入口：`D:/software/python/python pm/pm.py verify MOD-07`。

## 未决 shim 缺口（已写 mod_homeland.lua）
1. LogSystem 全局（Loader 职责，同 mod_activity）；2. PopText/PopYuanBaoBuyItemLayer 被 Definition.lua:666 覆盖成 UI 版，需 headless 静默层兜底（同 mod_task）；3. WEB_TIME 需显式 SetTime（探针内处理，非阻塞）。
另 2 条非 shim 记录：家园请求走 Net.request + MainLoop pump 绕开 WaitingLayer UI；getHouseId 依赖 HomelandAttr.fq.mid，探针用真模型方法建家。
上述缺口探针内均已临时绕过，不阻塞 headless 验收。运行期 state 用 finally 还原，未改 jhserver/data 只读指纹（gate PASS）。
