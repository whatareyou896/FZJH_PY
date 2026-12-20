# UI-06C 进度卡（ui-06c）

## 做了什么
- 新增 `core/e2e_gui.py`：offscreen GUI 点击流端到端（面板信号→wire_all handler→原版模型，非绕过界面调 API）：
  自管 7900 私服 → GameHost 登录建角 → MainWindow(51面板)+wire_all → HUD 真实角色 →
  任务接/交(state 6→5) → 地图移动(getStep=1/inroom)+挂机60s(pot/exp>0) →
  商店购买(银票5000→4990+入包+1) → 战斗入口(FightPanel快照+结算弹窗) →
  背包/属性回填真实角色 → upload_user_file_3 → 重启重建 GameHost(download 二次解密) →
  money/items/skills 一致 + GUI 重启复核 HUD。统一运行时（host.L/host.b），
  复用 e2e.py 的私服/快照/网络工具（R16 单一实现），字节级快照/还原只读区。
- `run_tests.py`：TESTS 28→29（+e2e_gui，needs_server=True/preserve_state=True/timeout300），
  SERVER_PROBES 加 e2e_gui，头部与汇总注释同步；test_report.md 由全量跑自动重写。

## 怎么跑（自检 PASS，rc=0）
- `D:/software/python/python pc_client/core/e2e_gui.py` → RESULT: PASS（16 项/0 失败）×2 两轮一致
- `run_tests.py --only e2e_gui` 集成验证（待并行 agent 完成后跑，避免 7900 竞态）
- `run_tests.py` 全量 29/29（待并行 agent 完成后跑）

## 未决 shim 缺口
- 无（未改公共 shim；`pm.py shims` 保持 0 PENDING）。
- 注意：并行开发 UI-06D/06E 期间 jhserver 有 active role 与状态文件变动，UI-06C 自检快照/还原
  只还原自己快照时存在的文件字节；最终基线统一还原在全部 agent 收工后做。
