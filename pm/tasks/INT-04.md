# INT-04 · 资源解包（可选）

- 波次：W6+　估时：2 人日　可选：True
- 依赖：无
- 状态：由 `pm/pm.py` 维护（见 `pm/board.json`）

## 所有权（只能改这些路径）

- `pc_client/assets_extract/**`
- `pc_client/assets/**`

> 只读：`apk_official_decrypted/**`、`jhserver/**`、`reports/*.md`；非 core 不得改公共 shim（缺口写 `pc_client/shims/requests/<module>.lua`）。

## 交付物

- 从 apk_official_decrypted/assets/res 提取 PNG/MP3/武学图标，Pillow 缩放
- 无资源时纯文本主题可 0 成本

## 验收

- 至少提取出图标集与世界地图缩略图各 10 张并可在 UI 中使用

- 自检命令（可复跑，退出码 0）：`D:/software/python/python pc_client/assets_extract/run.py`

## 给这个 agent 的指令

在 E:/PythonProject/fzjh_re/pc_client 写 assets_extract 工具：遍历 apk_official_decrypted/assets/res 下图片/音频（png/jpg/mp3），按用途归类到 pc_client/assets/icons|avatars|maps|audio，Pillow 缩放图标到 64px，输出索引 JSON 供 UI 使用。自检入口为 pc_client/assets_extract/run.py（退出码 0：提取并校验 icons/maps 各 >=10 张、index.json 有效）；产物写入 pc_client/assets/（icons|avatars|maps|audio + index.json）。不做任何写回 APK 的操作。

## 总头检视备注

- 2026-12-20 08:25 总头检视（R15/R16）：产物落 pc_client/assets/**，index.json 必需（供 UI-03/UI-05 消费）；png/mp3 注意入库体积（过大由总头定 .gitignore/裁剪）；不写回 APK；脚本不写死绝对路径。

## 收尾（照做）

1. `python pm/pm.py claim INT-04 --agent <你的名字>`
2. 写 `pm/progress/INT-04.md`（≤30 行：做了什么 / 怎么跑 / 未决 shim 缺口）
3. `python pm/pm.py submit INT-04`（自动跑自检 + 越界扫描）
4. 通过后等总头 `pm/pm.py accept INT-04`
