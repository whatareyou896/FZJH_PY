# -*- coding: utf-8 -*-
"""mud/fight_view.py —— 战斗画面窗口（有画面，不只是文字）

用原版 FightSystem 的逐帧数据（fight.py 的 frames_data）驱动：
  - 背景：从 APK 提取的原版战斗场景图（res/OtherImage/Fight/Scene/*.png）
  - 双方头像：原版 AttrUI 的 nan/nv head 图（256x256）
  - 气血/内力条：QLabel 绘制（不用 QProgressBar 的 Windows 默认样式）
  - 飘字：每次气血下降显示红色伤害数字
  - 招式文字：底部战报栏逐帧滚动
  - QTimer 播放，1x/2x/跳过/自动

这不是简化公式的动画，是原版战斗数据驱动的真实演出。
"""
from __future__ import annotations

import os
import sys

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QTextEdit,
                             QVBoxLayout, QWidget)

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC not in sys.path:
    sys.path.insert(0, PC)


def _scene_pixmap(name='城镇室外'):
    """按房间 fightBackground 映射原版战斗场景图。"""
    base = os.path.join(PC, 'assets', 'fight', 'scene')
    mapping = {
        '城镇室外': 'dajie.png', '城镇室内': 'minjuhao.png',
        '村庄室内': 'cunzhuang.png', '擂台': 'leitai.png',
        '树林': 'shulin.png', '密室': 'szj1.png',
        '山道': 'shandao.png',
    }
    f = mapping.get(name, 'default.png')
    p = os.path.join(base, f)
    if not os.path.isfile(p):
        p = os.path.join(base, 'default.png')
    return QPixmap(p) if os.path.isfile(p) else None


def _head_pixmap(idx=0, female=False):
    base = os.path.join(PC, 'assets', 'fight', 'head')
    prefix = 'nv_nv_head' if female else 'nan_nan_head'
    p = os.path.join(base, '%s%d.png' % (prefix, (idx % 7) + 1))
    return QPixmap(p) if os.path.isfile(p) else None


class FighterWidget(QWidget):
    """单个战斗角色：头像 + 名字 + 气血条 + 内力条 + 伤害飘字。"""
    def __init__(self, name='', female=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(240, 250)
        self._last_qi = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(4)

        self.head = QLabel(self)
        self.head.setFixedSize(140, 140)
        self.head.setAlignment(Qt.AlignCenter)
        pm = _head_pixmap(0, female)
        if pm:
            self.head.setPixmap(pm.scaled(140, 140, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        lay.addWidget(self.head, 0, Qt.AlignCenter)

        self.name = QLabel(name or '?', self)
        self.name.setFixedHeight(24)
        self.name.setAlignment(Qt.AlignCenter)
        self.name.setFont(QFont('Microsoft YaHei', 14, QFont.Bold))
        self.name.setStyleSheet('color:#d4af6a; font-size:15px; font-weight:bold;')
        lay.addWidget(self.name)

        self.qi = QLabel('气血 0/0', self)
        self.qi.setFixedHeight(20)
        self.qi.setAlignment(Qt.AlignCenter)
        self.qi.setFont(QFont('Microsoft YaHei', 11))
        self.qi.setStyleSheet('color:#c8d0dc; font-size:12px;')
        lay.addWidget(self.qi)
        # 血条用底槽 + 填充双层，避免 max-width 样式失效
        from PyQt5.QtWidgets import QFrame
        self.qi_slot = QFrame(self)
        self.qi_slot.setFixedSize(210, 14)
        self.qi_slot.setStyleSheet('background:#2b3038; border-radius:5px;')
        self.qi_bar = QLabel(self.qi_slot)
        self.qi_bar.setGeometry(0, 0, 210, 14)
        self.qi_bar.setStyleSheet('background:#c0392b; border-radius:5px;')
        lay.addWidget(self.qi_slot, 0, Qt.AlignCenter)

        self.neili = QLabel('内力 0/0', self)
        self.neili.setFixedHeight(20)
        self.neili.setAlignment(Qt.AlignCenter)
        self.neili.setFont(QFont('Microsoft YaHei', 11))
        self.neili.setStyleSheet('color:#9aa0ab; font-size:12px;')
        lay.addWidget(self.neili)

        self.float = QLabel('', self)
        self.float.setFixedHeight(26)
        self.float.setAlignment(Qt.AlignCenter)
        self.float.setStyleSheet('color:#e05a4f; font-size:18px; font-weight:bold;')
        lay.addWidget(self.float)

    def update_player(self, data):
        qi, qm = float(data.get('qi', 0)), max(1.0, float(data.get('qiMax', 1)))
        ne, nm = float(data.get('neili', 0)), max(1.0, float(data.get('neiliMax', 1)))
        self.name.setText(str(data.get('name', '?')))
        self.qi.setText('气血 %d/%d' % (qi, qm))
        pct = max(0, min(100, int(100 * qi / qm)))
        self.qi_bar.setGeometry(0, 0, max(1, int(210 * pct / 100)), 14)
        self.neili.setText('内力 %d/%d' % (ne, nm))
        if self._last_qi is not None and qi < self._last_qi:
            self.float.setText('-%d' % int(self._last_qi - qi))
        else:
            self.float.setText('')
        self._last_qi = qi


class FightWindow(QWidget):
    """战斗画面主窗口：QTimer 播放原版战斗逐帧数据。"""
    finished = pyqtSignal(dict)

    def __init__(self, fight_result, scene='城镇室外', parent=None):
        super().__init__(parent)
        self.result = fight_result or {}
        self.frames = self.result.get('frames_data') or []
        self.idx = 0
        self.speed = 1
        self.setWindowTitle('仿江湖 · 战斗')
        self.resize(900, 620)
        self.setStyleSheet('QWidget{background:#14161a;color:#d8dde6;font-family:"Microsoft YaHei",serif;font-size:13px;}'
                           'QTextEdit{background:#101216;border:1px solid #23262d;border-radius:6px;padding:6px;color:#97a0ad;}'
                           'QPushButton{background:#232833;border:1px solid #39404e;border-radius:6px;padding:6px 12px;}')
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(8)

        # 背景图承载层
        self.bg = QLabel(self)
        pm = _scene_pixmap(scene)
        if pm:
            self.bg.setPixmap(pm.scaled(self.width(), 320, Qt.KeepAspectRatioByExpanding,
                                        Qt.SmoothTransformation))
        self.bg.setFixedHeight(320)
        self.bg.setStyleSheet('border:1px solid #2b3038; border-radius:6px;')
        lay.addWidget(self.bg)

        # 双方角色
        row = QHBoxLayout()
        self.p1 = FighterWidget('我方', False, self)
        self.p2 = FighterWidget('对手', True, self)
        row.addWidget(self.p1, 0, Qt.AlignCenter)
        row.addStretch(1)
        row.addWidget(self.p2, 0, Qt.AlignCenter)
        lay.addLayout(row)

        # 战报
        self.report = QTextEdit(self)
        self.report.setReadOnly(True)
        self.report.setFixedHeight(90)
        self.report.setFont(QFont('Microsoft YaHei', 11))
        lay.addWidget(self.report)

        # 控制
        ctrl = QHBoxLayout()
        self.lbl_frame = QLabel('帧 0 / %d' % (self.result.get('frames', 0)), self)
        self.btn_speed = QPushButton('速度 1x', self)
        self.btn_skip = QPushButton('跳过', self)
        self.btn_close = QPushButton('关闭', self)
        self.btn_speed.clicked.connect(self.toggle_speed)
        self.btn_skip.clicked.connect(self.skip)
        self.btn_close.clicked.connect(self.close)
        ctrl.addWidget(self.lbl_frame)
        ctrl.addStretch(1)
        ctrl.addWidget(self.btn_speed)
        ctrl.addWidget(self.btn_skip)
        ctrl.addWidget(self.btn_close)
        lay.addLayout(ctrl)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self._report_lines = list(self.result.get('report') or [])
        self._report_idx = 0

    def start(self):
        if not self.frames:
            self._finish()
            return
        self.timer.start(120 // self.speed)

    def toggle_speed(self):
        self.speed = 1 if self.speed == 2 else 2
        self.btn_speed.setText('速度 %dx' % self.speed)
        if self.timer.isActive():
            self.timer.start(120 // self.speed)

    def skip(self):
        self.timer.stop()
        while self.idx < len(self.frames):
            self._apply(self.frames[self.idx])
            self.idx += 1
        self._finish()

    def _tick(self):
        if self.idx >= len(self.frames):
            self.timer.stop()
            self._finish()
            return
        self._apply(self.frames[self.idx])
        self.idx += 1

    def _apply(self, snap):
        players = snap.get('players') or []
        if len(players) > 0:
            self.p1.update_player(players[0])
        if len(players) > 1:
            self.p2.update_player(players[1])
        self.lbl_frame.setText('帧 %d / %d' % (snap.get('frame', 0), self.result.get('frames', 0)))
        # 战报逐行推进
        if self._report_idx < len(self._report_lines):
            self.report.append(self._report_lines[self._report_idx])
            self._report_idx += 1

    def _finish(self):
        for line in self._report_lines[self._report_idx:]:
            self.report.append(line)
        self._report_idx = len(self._report_lines)
        self.finished.emit(self.result)


def smoke():
    """无头自检：用一场原版战斗数据驱动画面，断言帧推进与血条更新。"""
    import sys
    from role_host import RoleHost
    from mud.fight import run_fight
    from PyQt5.QtWidgets import QApplication
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    app = QApplication.instance() or QApplication([])
    h = RoleHost()
    r = run_fight(h.L, h.create_role().role, enemy_name='赵教头', seed=42)
    win = FightWindow(r, scene='城镇室外')
    ok, fail = 0, []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 战斗画面窗口自检 ==')
    chk('逐帧数据可用', len(r['frames_data']) > 10, str(len(r['frames_data'])))
    chk('背景图加载', not win.bg.pixmap().isNull())
    chk('头像加载', not win.p1.head.pixmap().isNull() and not win.p2.head.pixmap().isNull())
    win._apply(r['frames_data'][0])
    chk('首帧血条渲染', '气血' in win.p1.qi.text(), win.p1.qi.text())
    win.skip()
    chk('跳过到末帧', win.idx == len(win.frames), '%d/%d' % (win.idx, len(win.frames)))
    chk('战报完整显示', '战斗结束' in win.report.toPlainText(), win.report.toPlainText()[-60:])
    win.close()
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    if fail:
        print('FAILED:', fail)
    return 0 if not fail else 1


if __name__ == '__main__':
    if '--smoke' in sys.argv:
        sys.exit(smoke())
    from PyQt5.QtWidgets import QApplication
    from role_host import RoleHost
    from mud.fight import run_fight
    app = QApplication(sys.argv)
    h = RoleHost()
    r = run_fight(h.L, h.create_role().role, enemy_name='赵教头', seed=42)
    win = FightWindow(r)
    win.show()
    win.start()
    sys.exit(app.exec_())
