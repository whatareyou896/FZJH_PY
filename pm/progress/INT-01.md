# INT-01 进度卡 · 端到端联调（客户端 <-> 私服 7900）

## 做了什么
产出 `pc_client/core/e2e.py`（21 项 PASS，rc=0）+ `reports/pc_client_progress.md`（联调问题清单）。
真实全链路（非 grep/桩）：refetch 确认 7900 空闲并清残留 → 启动私服 → handshake →
启动闸门 → create_role 建号 → User:loadRole → 任务 task16 acceptTask → fb01 getStep+
addRoomRole → 挂机 60s 原版 CalHangUpTaskRewards → 商店 Store:buyGoods（银票 5000→4990）
→ 背包写入真物品 → upload_user_file_3（FZJH03 加密）→ 关服 → 重启 → download 再登录
→ 核对 money/items/skills → 再上传 → 再重启 → 再核对（连续两次重启数据一致）。

## 怎么跑 / 验收
```
cd E:/PythonProject/fzjh_re
D:/software/python/python pc_client/core/e2e.py    # PASS（21/0），rc=0
```
启动前 refetch 清残留 LISTENING，跑完释放 7900；每轮会话带 Session 重试（4 次），
对抗 QA P1 并发 agent 互杀私服导致的握手 ConnectionError；submit 后补的该加固
已重跑 verify rc=0。多轮独立运行均 PASS、最终角色 money=77777/items/skills 一致；
运行期 jhserver 状态 19 份快照+finally 还原，逐文件字节一致（changed=0）；gate 只读区未动。

## 关键接口差异（已记入 reports/pc_client_progress.md）
1. `download_user_file_2` 的 data 是 JHHU02 二次加密（`465a4a483033...`），
   需再 `net.decrypt` 一次；`core/boot.py:download_role()` 直接 json.loads 会
   JSONDecodeError——e2e 用正确二次解密，未改 boot.py（非 owned）。
2. upload 前必须 create_role 建立 active role，否则 key=legacy 被忽略。
3. 服务端 wallet reconcile 覆盖客户端 money/items（重启后回归账本值），
   三要素在两次重启间一致成立，但客户端本地改动不全部落盘（联调发现，供后续卡）。
4. 并发 agent 争用 7900 会轮换 session key 致 upload 回包解密失败（QA P1/R17）。

## 未决 shim 缺口（不阻塞）
无新增公共 shim。联调中 `get_ckitems_list` 协程报 `isNeedNewEncript` nil
（mod_biwu.lua 已登记的 HttpManager 桩缺口），不影响主链路；属 core 待合并项。
