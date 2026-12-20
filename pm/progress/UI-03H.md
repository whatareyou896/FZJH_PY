# UI-03H · UI-03 探针收尾修复（P2①–④）

- 状态：四项已修，自检通过，待总头 accept。

## 做了什么（仅改 pc_client/probes/ui/run.py）

1. **mkdtemp 泄漏（4 处）**：`_b_boot` 改 `TemporaryDirectory(prefix='fz_ui03_')` 并返回 tmpdir，
   由 `main_panels_b` 持有、结束时 `cleanup()`；B0 无资产降级、B5 导出目录、B5 导入运行时
   全部改 `with tempfile.TemporaryDirectory(...)`（导入用 `td_imp` 并在退出前 `del L2, st2`）。
2. **删本地 PopText 兜底**：`_b_boot` 去掉 `g.PopText = lambda` 与 `__POP` 自定义捕获；
   `main_panels_b` 新增 3 项断言（CORE-06H 先例）：boot 注入的 `PopText`/`RichPrint` 为
   function 且调用返回 nil、`PopYuanBaoBuyItemLayer` 为 function。
3. **B3 弱断言/QTimer**：删 `lambda: check(..., True)` 与 `_on_tick()`×60 私有快进；
   用 `PyQt5.QtTest.QSignalSpy` 监听 `hangup_finished`/`hangup_tick`：`start_hangup(60)`
   验证起点后可 `stop_hangup()`；再 `start_hangup(3)` **真等** QTimer，断言 finished 计数==1、
   tick 值 [2,1,0]、剩余 0 且已停；原版 60s 产出 `pot/exp>0` 与回填（seconds==60）保留。
4. **B4 私有构造改公开入口**：`Store:create()+setRole()+setStore()+公开 initStore(0, cb)`
   （仅替换网络函数 `HttpManagerEx:getMerchantStoreList` 喂入 goodsList/currencyList，
   跑完恢复原函数）；删除手写 `_store/_storeBag/__initCurrencyList/_bagRole`；断言改公开
   `getStoreBagItem(1):getItemId()`=`mianju1242`、`getCurrencyNum("yinpiao")` 5000→4990、
   `getRoleItemNum()` 0→1 且 `getRoleBoughtItems()` 出现「判官 X 1」。

## 怎么跑 / 验证

- `D:/software/python/python pc_client/probes/ui/run.py --panels B` → **PASS，rc=0，52 项**
  （原 46 项行为断言全保留，新增 6 项；约 11.7s）。
- 连跑 2 轮 --panels B 均 PASS，Temp 目录 `fz_ui03_*` 残留 **0**。
- 默认无参（UI-01）PASS rc=0、`--panels A`（UI-02）PASS rc=0（不回归）。
- 关键值不变：接任务 state 6→5、getStep=1、挂机 60s 产出 pot/exp>0、银票 5000→4990
  + 入包 0→1（X 1）、zip 导出再导入 RoleData 全字段相等；改动仅 `probes/ui/run.py`。

## 未决 shim 缺口

- `pm.py shims` 仍 3 条 PENDING：`mod_biwu` / `mod_meridian` / `mod_fight`（非本卡范围）。
- 备注：审计 P2② 提到的 `probes/task/run.py` 同款 PopText 兜底不在本卡 owned 范围，留后续清理。
