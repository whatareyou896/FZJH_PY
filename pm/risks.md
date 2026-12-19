# 风险登记（live）

> 每风险一行；状态：OPEN / WATCH / HIT（已发生） / CLOSED。由总头在周合并时更新。
> 依据：`reports/Python客户端重构-工作量估算与Agent分工.md` §5。

| # | 风险 | 影响 | 对冲措施 | 责任 | 状态 |
|---|---|---|---|---|---|
| R1 | 模型 init 尾部拉 UI（`Role:init` 4 处；presenter 直调 Layer 单例） | 模块 agent 反复卡住、返工 | CORE-02 的 UI 静默开关 + 哑对象；探针用 pcall 分段定位；缺口走 shim 请求 | core | OPEN |
| R2 | `MainCoroutinePool` / `while yield` 语义不对 | 所有 HTTP 回调挂死 | CORE-04 先写 3 个协程用例再上业务 | core | OPEN |
| R3 | 会话密钥 FZJH03 / 签名头 time-nonce-signature 对不上 | 全线解密失败 | 复用 `jhserver/fz_crypto.py` + `BaseHttp:getNouceAndSig` 双向对拍；先单点打通 `get_time` | core | OPEN |
| R4 | 676 接口中私服未覆盖的 | 个别界面报错 | CORE-07 录制回放 + 统一"接口降级桩"（返回空数据并记日志，不崩） | core | OPEN |
| R5 | 存档字段漂移（`m_volume` `_flags` `nextRole`） | 导真实档失败 | CORE-01 验收强制用 APK 自带存档；字段白名单取 `role_data.py BRIEF_KEYS` | core | OPEN |
| R6 | 战斗随机数不可复现 | 无法对拍 | `FightUtil.setRandomSeed` 固定种子 + 3 场基线快照 | MOD-06 | OPEN |
| R7 | **PyInstaller 未安装** | 打包卡壳 | `pip install pyinstaller`（联网）；离线用 embeddable Python + 目录分发 | INT-03 | WATCH |
| R8 | UI 工作量被低估（交互态/提示/红点/动效） | M2/M3 拖期 | MVP 只承诺 13 屏 + 文本/按钮级交互；动效不做；UI-05 列可选 | UI-* | OPEN |
| R9 | 多 agent 并发写冲突 / 公共 shim 被踩 | 返工、合并堵车 | `pm.py claim` 路径重叠检测 + submit 越界扫描 + 只读区指纹 | 总头 | OPEN（已上机制） |
| R10 | 没有版本控制，改坏了退不回 | 只能靠快照定位 | 框架预留：`pm.py` 不依赖 git；**建议尽早 `git init` 只追踪 `pc_client/` `pm/` `reports/`**（apk_decrypted 进 .gitignore） | 总头 | WATCH |
