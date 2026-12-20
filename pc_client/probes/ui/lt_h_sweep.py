# -*- coding: utf-8 -*-
"""lt_h_sweep.py —— UI-05H 次要弹窗/零星屏扫尾自检（offscreen，8 屏）

遵循 QA(1200) 硬要求：复用 _common.chk；≥8 屏各有「打开 + 数据/对象非空 + 真实动作」
断言，逐屏清单入进度卡；禁止恒真 `>=0` / `~= nil` 当主断言（校验类型/关键字段）；
TemporaryDirectory 隔离 saves。

每屏 3 断言：
  ① 打开：offscreen 实例化 + show()，isVisible() 为真且类型为 QDialog
  ② 数据/对象：screen_id == 具体字符串、fields 数量 == 原版控件字段数、
     detail_text 含具体文案（非恒真）
  ③ 真实动作：btn_ok 点击 → action_requested 信号发射 + answer()=='ok'

运行时：QT_QPA_PLATFORM=offscreen + BootRuntime（静默层由 boot 提供）。
用法：D:/software/python/python pc_client/probes/ui/lt_h_sweep.py
"""
from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)
sys.path.insert(0, os.path.dirname(HERE))                  # probes/（_common.py）

from PyQt5.QtWidgets import QApplication, QDialog            # noqa: E402
from _common import chk, sec, FAILS, OKS                    # noqa: E402  QA① 复用公共 chk


def boot():
    """BootRuntime 全全局装配 + 装角色 + RoleHandle（TemporaryDirectory 隔离）。"""
    from core.boot import BootRuntime
    from role_host import RoleHandle
    td = tempfile.TemporaryDirectory(prefix='fz_lt_h_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role()
    b.load_role()
    return b, RoleHandle(b, b.role), td


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.misc_dialogs import DIALOG_CLASSES

    print('== UI-05H 次要弹窗/零星屏扫尾自检（offscreen，8 屏）==')
    b, role_handle, td = boot()

    # 逐屏期望清单：screen_id -> (fields 数, detail 必含文案)
    EXPECT = {
        'binding_mail':      (4, '绑定邮箱'),
        'binding_shiming':   (4, '实名认证'),
        'archive':           (5, '角色存档概览'),
        'update':            (1, '版本更新'),
        'agreement':         (1, '用户协议'),
        'retrieve_archive':  (4, '找回存档'),
        'set_name':          (3, '设置角色'),
        'switch_server':     (2, '切换游戏服务器'),
    }

    chk('弹窗清单覆盖 ≥8 屏', len(DIALOG_CLASSES) >= 8, len(DIALOG_CLASSES))
    swept = []

    for C in DIALOG_CLASSES:
        sec('屏 %s（%s）' % (C.SCREEN_ID, C.__name__))
        d = C.create(role_handle=role_handle)
        # ① 打开 + 类型（非恒真：必须 QDialog 实例）
        d.show()
        chk('%s 可打开且为 QDialog' % C.SCREEN_ID,
            isinstance(d, QDialog) and d.isVisible(), type(d).__name__)

        # ② 数据/对象：screen_id 具体值 + fields 数量 + detail 文案（非恒真）
        exp_n, exp_text = EXPECT[C.SCREEN_ID]
        fields = d.fields()
        detail = d.detail_text()
        chk('%s 对象字段校验（id=%s, fields=%d）' % (C.SCREEN_ID, C.SCREEN_ID, exp_n),
            d.screen_id == C.SCREEN_ID and isinstance(fields, list)
            and len(fields) == exp_n and all(isinstance(f, str) and f for f in fields),
            (d.screen_id, fields))
        chk('%s 原版文案可读（%s）' % (C.SCREEN_ID, exp_text),
            exp_text in detail and d.title_lbl.text() == C.TITLE, detail[:60])

        # ③ 真实动作：按钮点击 → 信号 + answer（非恒真：必须 ok）
        got = []
        d.action_requested.connect(lambda k: got.append(k))
        d.btn_ok.click()
        chk('%s 确定按钮动作（ok）' % C.SCREEN_ID,
            got == ['ok'] and d.answer() == 'ok', (got, d.answer()))
        d.close()
        swept.append(C.SCREEN_ID)

    sec('汇总')
    chk('逐屏清单全覆盖（8 屏）', len(swept) == 8 and set(swept) == set(EXPECT), swept)

    td.cleanup()
    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    if FAILS:
        print('FAILED:', FAILS)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
