# UI-03H · UI-03 探针收尾修复（P2：mkdtemp 泄漏 / 冗余 PopText 兜底 / B3 弱断言 / B4 私有构造）

- 波次：W5　估时：0.3 人日　可选：False
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/probes/ui/run.py`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- probes/ui/run.py：mkdtemp 改 TemporaryDirectory 或 finally 清理（4 处：_b_boot/556/744/756），连跑 2 轮无 fz_ui03_* 残留
- 删除 _b_boot 中 g.PopText lambda 与自定义 PopText 捕获（__POP 无断言使用），改为断言 boot 注入的 PopText/RichPrint 为静默（调用返回 nil）、PopYuanBaoBuyItemLayer 为函数（CORE-06H 先例）
- B3：hangup_finished 改 QSignalSpy（或真等短 interval）计数==1，不再用 lambda: check(..., True)，去掉 `_on_tick()` ×60 私有快进
- B4：不使用 `_store/_storeBag/__initCurrencyList/_bagRole` 私有字段冒充公开链——改公开构造入口；若原版无公开入口则降级标注 [辅助] 并保留公开结果断言（getCurrencyNum / 背包计数）

## 验收

- probes/ui/run.py --panels B PASS；默认无参与 --panels A PASS
- 连跑 2 轮 --panels B Temp 目录无 fz_ui03_* 残留
- 断言值不变：接任务 6→5 / getStep=1 / 挂机 60s 产出 / 购买 5000→4990+入包 / zip 182 键相等

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/probes/ui/run.py --panels B`

## 给这个 agent 的指令

审计报告 pm/audit/2026-12-20_0919.md P2①–④ 与 §6 UI-03 返工清单：在 E:/PythonProject/fzjh_re/pc_client/probes/ui/run.py 修探针遗留问题（只改该文件）：① 4 处 tempfile.mkdtemp(prefix=fz_ui03_*) 改为 contextlib/ TemporaryDirectory 或 try/finally 清理，保证连跑两轮 Temp 无残留；② _b_boot 里 g.PopText = lambda... 与 L.execute 里的自定义 PopText 捕获（__POP 未被断言使用）删除，改断言 boot 已注入静默 PopText/RichPrint（main_panels_b 在 assemble 后检查 type(PopText)==function 且调用返回 nil）与 PopYuanBaoBuyItemLayer 为函数；③ B3 中 map_p.hangup_finished.connect(lambda: check(..., True)) 弱断言改 QSignalSpy（PyQt5.QtTest）或缩短计时真等，断言 signal 计数==1，去掉直接循环调 map_p._on_tick() 的私有快进；④ B4 中 __store._store/_storeBag/__initCurrencyList/_bagRole 私有构造：优先改公开入口（Store:create()/公开 setter）；确实没有就标注 [辅助] 并保留公开结果断言。不得削弱现有 46 项行为断言。自检 D:/software/python/python pc_client/probes/ui/run.py --panels B 与默认无参、--panels A 均 rc=0。

## 总头检视备注

- 2026-12-20 10:15 总头依据 QA 审计 2026-12-20_0919 P2①②③④ 开卡（R23）。

## 收尾（照做）

1. `python pm/pm.py claim UI-03H --agent <你的名字>`
2. 写 `pm/progress/UI-03H.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit UI-03H`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept`
