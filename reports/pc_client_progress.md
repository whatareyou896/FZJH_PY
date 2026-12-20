# PC 客户端重构 · 联调问题清单（INT-01）

> 生成：2026-12-20 · 端到端自检 `D:/software/python/python pc_client/core/e2e.py`（21 项 PASS）
> 私服 `127.0.0.1:7900`（`fz_boot_server.py --port 7900 --no-relay`，真实全链路，非 grep/桩）。

## 一、端到端闭环结果（3 次进程重启，数据一致）

| 阶段 | 真实操作 | 结果 |
|---|---|---|
| 首登 | handshake → 启动闸门 → create_role → User:loadRole | OK，角色 name/lv/atk 可读 |
| 操作 | task16 acceptTask / fb01 getStep+addRoomRole / 挂机 60s / Store:buyGoods | 全 OK（state=6 / getStep=1 / pot+exp>0 / 银票 5000→4990） |
| 上传 | upload_user_file_3/kaishi/3（JMForLua FZJH03 加密 {userAttr}） | saveStored=true |
| 重启 1 | 关服→启动→download_user_file_2→再登录 | money/items/skills 与首轮一致 |
| 重启 2 | 再上传→再重启→再登录 | 连续两次重启 money/items/skills 全一致 |

## 二、接口差异 / 踩坑清单

1. **download_user_file_2 的 data 是二次加密（JHHU02 容器）**：
   应答外层经 `net.decrypt(text)` 得 `{errcode,data}`；其中 `data` 仍是
   `465a4a483033...`（hex 的 "FZJH03"）密文串，需**再** `net.decrypt(data)`
   才得到 `[{role}]`。`pc_client/core/boot.py:download_role()` 直接
   `json.loads(doc['data'])` → `JSONDecodeError: Extra data`。
   e2e 用正确二次解密（未改 boot.py，非 owned）。**建议 core 后续修 boot.py**。

2. **upload 必须先 create_role 建立 active role**：
   无 active role 时 `_canonical_save_key()` 返回 `legacy`，upload 被服务端
   忽略（回 `primeryKey:"legacy"`、无 saveStored）。真实客户端首登走
   create_role 分配 userid → 写回角色 → upload，e2e 照此。

3. **服务端对钱包/背包以自身账本为准**：
   客户端 `role:addAttr("money",+1234)` / `addItemCount` 后上传，重启下载
   回来 money 回归账本值、items 归空（wallet reconcile 覆盖）。
   三要素在"连续两次重启后彼此一致"成立（验收要求），但**不等于客户端
   本地改动全部落盘**——这是联调发现的真实语义差异，供后续存档/钱包卡跟进。

4. **并发会话竞争 7900**：QA 审计（`pm/audit/2026-12-20_0919.md`）P1 指出
   多 agent 并行会互相杀私服/轮换 session key，导致 upload 回包解密失败
   （errcode=-1、plain 空）。e2e 在启动时 refetch 确认端口空闲并清理残留
   LISTENING，跑完释放；根治建议 R17 套件级互斥锁。

5. **Store:buyGoods 改的是 clone 的 `_bagRole`**：商店购买真实扣 store 货币、
   加物品到 `s._bagRole`（role 的 clone），不动真角色背包；E2E 另用真角色
   `addItemCount` 验证背包写入。属原版模型设计，非 bug。

## 三、只读区保护

运行期 `jhserver/**` 状态（wallet/account_archive/identity/saves 等 19 份）
在 e2e 启动前快照、finally 还原；实测运行前后逐文件字节一致（changed=0）。
不写回 APK、不改 apk_* 解密产物。
