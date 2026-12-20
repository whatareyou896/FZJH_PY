# -*- coding: utf-8 -*-
"""mud/app.py —— 文字 MUD 可玩切片窗口（回应用户"玩不了"的问题）

单一窗口 = 状态条 + 场景文字 + 选项按钮 + 滚动输出栏。
不再有 51 个孤立面板：所有操作都在这一个循环里完成。

用法：
  D:/software/python/python pc_client/mud/app.py             # 真实档文字游戏窗口
  QT_QPA_PLATFORM=offscreen D:/software/python/python pc_client/mud/app.py --smoke
"""
from __future__ import annotations

import os
import sys

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC not in sys.path:
    sys.path.insert(0, PC)

from PyQt5.QtCore import Qt                                    # noqa: E402
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout,
                             QLabel, QPushButton, QScrollArea, QTextEdit,
                             QVBoxLayout, QWidget)             # noqa: E402

from mud.engine import MudEngine                              # noqa: E402

SMOKE = '--smoke' in sys.argv
STYLE = '''
QWidget { background: #14161a; color: #d8dde6; font-family: "Microsoft YaHei", "SimSun", serif; font-size: 14px; }
QLabel#title { color: #d4af6a; font-size: 18px; font-weight: bold; }
QLabel#status { color: #9aa0ab; font-size: 13px; }
QTextEdit#scene { background: #1b1e24; border: 1px solid #2b3038; border-radius: 6px; padding: 10px; color: #c8d0dc; line-height: 150%; }
QTextEdit#log { background: #101216; border: 1px solid #23262d; border-radius: 6px; padding: 8px; color: #97a0ad; }
QPushButton { background: #232833; border: 1px solid #39404e; border-radius: 6px; padding: 8px 14px; color: #d8dde6; text-align: left; }
QPushButton:hover { background: #2e3542; }
QScrollArea { border: none; }
'''


class MudWindow(QWidget):
    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine or MudEngine()
        self.setWindowTitle('仿江湖 · 文字版')
        self.resize(900, 680)
        self.setStyleSheet(STYLE)
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        self.lbl_title = QLabel('仿江湖', self)
        self.lbl_title.setObjectName('title')
        self.lbl_status = QLabel('', self)
        self.lbl_status.setObjectName('status')
        root.addWidget(self.lbl_title)
        root.addWidget(self.lbl_status)

        self.scene = QTextEdit(self)
        self.scene.setObjectName('scene')
        self.scene.setReadOnly(True)
        self.scene.setMinimumHeight(160)
        root.addWidget(self.scene, 2)

        opts = QWidget(self)
        self.opts_layout = QVBoxLayout(opts)
        self.opts_layout.setContentsMargins(0, 0, 0, 0)
        self.opts_layout.setSpacing(4)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setWidget(opts)
        scroll.setMaximumHeight(210)
        root.addWidget(scroll, 1)
        self.opts_widget = opts

        self.log = QTextEdit(self)
        self.log.setObjectName('log')
        self.log.setReadOnly(True)
        root.addWidget(self.log, 2)

        self.refresh()

    def refresh(self, lines=None):
        s = self.engine.snapshot()
        self.lbl_status.setText(
            '%s · Lv%s · 气血 %s · 内力 %s · 银两 %s · 房间 %d/45 · 击败 %d' % (
                s.get('name'), s.get('lv'), s.get('qi'), s.get('neili'),
                s.get('money'), len(self.engine.visited), self.engine.kills))
        self.scene.setPlainText('\n'.join(self.engine.look()))
        if lines:
            for ln in lines:
                self.log.append(ln)
            self.log.append('')
        while self.opts_layout.count():
            item = self.opts_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        for key, label in self.engine.options():
            btn = QPushButton(label, self.opts_widget)
            btn.clicked.connect(lambda _=False, k=key: self.on_action(k))
            self.opts_layout.addWidget(btn)

    def on_action(self, key):
        is_fight = key.startswith('fight:') and not SMOKE
        lines = self.engine.act(key)
        self.refresh(lines)
        if is_fight and getattr(self.engine, 'last_fight', None):
            # 弹出战斗画面窗口：原版场景图 + 头像 + 血条 + 飘字 + 战报
            from mud.fight_view import FightWindow
            fwin = FightWindow(self.engine.last_fight,
                               scene=self.engine.last_fight.get('scene', '城镇室外'),
                               parent=self)
            self._fight_window = fwin   # 保持引用，防 GC
            fwin.show()
            fwin.start()


def smoke():
    """无头自检：连续走几步 + 战斗 + 状态，断言输出非空、房间真的变了。"""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    app = QApplication.instance() or QApplication([])
    eng = MudEngine()
    win = MudWindow(eng)
    ok = 0
    fail = []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 文字 MUD 可玩切片自检 ==')
    chk('房间配表加载（fb01 45 房）', len(eng.rooms) == 45, str(len(eng.rooms)))
    chk('起始房间有描述', bool(eng.look()[1]), eng.look()[1][:40])
    opts = eng.options()
    chk('有出口选项', any(k.startswith('go:') for k, _ in opts), str(opts[:3]))
    before = eng.room_id
    go = next((k for k, _ in opts if k.startswith('go:')), None)
    if go:
        eng.act(go)
        chk('移动后房间改变', eng.room_id != before, '%s -> %s' % (before, eng.room_id))
    chk('NPC 真名加载', any(str(v.get('name', '')).strip() for v in eng.npcs.values()),
        str(len(eng.npcs)))
    chk('对话文本加载', len(eng.texts) > 0, str(len(eng.texts)))
    chk('任务加载（打败张风）', bool(eng.quest) and '张风' in eng.quest[0]['target'],
        str(eng.quest))
    # 对话：在武馆大院找赵教头
    eng.room_id = 'fb01_02'
    talk = next((k for k, _ in eng.options() if k.startswith('talk:')), None)
    if talk:
        out = eng.act(talk)
        chk('对话进入（有台词）', eng.dialog is not None and len(out) > 1, str(out[:2]))
        eng.act('dlg:leave')
        chk('对话可退出', eng.dialog is None)
    # 任务链接取
    eng.act('quest:accept')
    chk('任务可接取', eng.quest_state == 'accepted', str(eng.quest_state))
    # 战斗：原版 FightSystem 完整版（可能较慢，用固定 seed）
    import time as _t
    t0 = _t.time()
    out = eng.act('fight:fb01r02_1b')  # 赵教头
    dur = _t.time() - t0
    chk('原版战斗有战报', any('战斗结束' in x or '逻辑帧' in x for x in out), str(out[:1]))
    fd = (getattr(eng, 'last_fight', {}) or {}).get('frames_data') or []
    chk('战斗逐帧演出数据可用', len(fd) > 10, str(len(fd)))
    from mud.fight_view import FightWindow
    fwin = FightWindow(eng.last_fight, scene=eng.last_fight.get('scene', '城镇室外'))
    chk('战斗画面窗口构建', not fwin.bg.pixmap().isNull() and not fwin.p1.head.pixmap().isNull())
    fwin.skip()
    chk('战斗画面播完有战报', '战斗结束' in fwin.report.toPlainText())
    fwin.close()
    print('    (原版战斗耗时 %.1fs)' % dur)
    eng.act('status')
    chk('状态输出含角色名', any('Lv' in x for x in eng.log[-4:]), str(eng.log[-4:]))
    win.refresh()
    chk('窗口渲染场景非空', bool(win.scene.toPlainText()))
    chk('窗口有选项按钮', win.opts_layout.count() >= 3, str(win.opts_layout.count()))
    win.close()
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    if fail:
        print('FAILED:', fail)
    return 0 if not fail else 1


def main():
    if SMOKE:
        return smoke()
    app = QApplication(sys.argv)
    win = MudWindow()
    win.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
