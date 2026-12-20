# 进度卡模板（dev 写 `pm2/progress/<ID>.md`，submit 前必填，正文 ≥20 字）

# <ID> 进度卡 · <任务标题>

- 会话: dev-a（或 dev-b）
- 提交时间: YYYY-MM-DD HH:MM

## 做了什么

- （对应任务卡的交付物逐条写：新增/修改了哪些文件、关键函数/类名、契约键名/动作键）

## 怎么跑（verify）

- 命令: `python pc_client/mud/tests/test_xxx.py`
- 结果: rc=0，`RESULT: PASS (n/n)`

## 改动文件

- `pc_client/mud/xxx.py`（新增/修改，说明改动点）
- `pc_client/mud/tests/test_xxx.py`（新增）

## 未决问题 / 留给 QA 的话

- （口径说明、兼容处理、未识别情况的降级策略、已知限制；没有就写「无」）
