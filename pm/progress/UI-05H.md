# UI-05H 进度卡 · 长尾界面·扫尾（次要弹窗/零星屏）

## 做了什么
- `misc_dialogs.py`：8 个次要弹窗（自绘 QDialog，不用 QMessageBox——offscreen 段错误），
  基类 `_BaseDialog` + 8 子类，各提供 `create(parent=None,role_handle=None)` 工厂、原版控件字段名、
  确定/取消按钮信号；构造 `(role_handle=None,parent=None)`，复用 asset_icon 降级，无动效。
- `probes/ui/lt_h_sweep.py`：复用 `_common.chk/sec`（QA①）；offscreen + BootRuntime + TemporaryDirectory；
  逐屏 3 断言（打开且为 QDialog / 对象字段校验非恒真 / 确定按钮真实动作），QA② 禁恒真。

## 逐屏清单（8 屏，全部 PASS）
| 屏 | screen_id | 原版控件字段 | 文案 |
|---|---|---|---|
| BindingMail | binding_mail | 4 | 绑定邮箱 |
| BindingShiMingInfo | binding_shiming | 4 | 实名认证 |
| Archive | archive | 5 | 角色存档概览（exp/name 走真实 RoleHandle） |
| Update | update | 1 | 版本更新 |
| Agreement | agreement | 1 | 用户协议 |
| RetrieveArchive | retrieve_archive | 4 | 找回存档 |
| SetName | set_name | 3 | 设置角色 |
| SwitchServer | switch_server | 2 | 切换游戏服务器 |

## 怎么跑
- `D:/software/python/python pc_client/probes/ui/lt_h_sweep.py` → PASS（34 项 / 0 失败），rc=0；两轮断言行完全一致。

## 未决 shim 缺口
- 无（本卡不涉及 Lua/shim）。弹窗按任务卡「可打开 + 合法空态 + 真实按钮动作」级断言，
  字段取自原版 res/Layer UI 控件名；不做动效。

## 备注
- 越界干净：own=2（正好 2 个 owned 文件），violations=0，无并发干扰。QA③ 满足（TemporaryDirectory 隔离 saves）。
