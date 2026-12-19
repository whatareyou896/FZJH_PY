# -*- coding: utf-8 -*-
"""pc_client/ui/fight_view.py —— 战斗演出视图（UI-04）

与 FightRunner 解耦：只消费"逐帧快照 + 事件流"结构化数据（由 MOD-06 runner
在后台线程产出、经 UiBridge 主线程派发），不碰 Lua runtime、不跑战斗逻辑。

数据结构（snapshot dict）：
  {frame, eventCount, players:[{id, name, qi, qiMax, neili, neiliMax, tili}],
   actionText, result, done}
演出：QTimer 按 1x/2x 节奏从队列取帧 → 更新血条/内力条/招式名/飘字；
      跳过(skip) 直接清空队列并出结算；auto 模式由 QTimer 自动推进。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal, QTimer
from PyQt5.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel,
                             QProgressBar, QPushButton, QVBoxLayout, QWidget)

from ui.widgets.rich_text import RichText


def _fmt(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-9:
        return '%d' % round(f)
    return '%.1f' % f


class FighterCard(QFrame):
    """单个战斗角色卡：姓名 + 气血/内力条 + 飘字。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('Panel')
        self._name = QLabel('', self)
        self._name.setStyleSheet('font-size: 14px; color: #d4af6a; font-weight: bold;')
        self._qi = QProgressBar(self)
        self._qi.setRange(0, 100)
        self._qi.setTextVisible(True)
        self._qi.setFormat('气血 %v%%')
        self._neili = QProgressBar(self)
        self._neili.setRange(0, 100)
        self._neili.setTextVisible(True)
        self._neili.setFormat('内力 %v%%')
        self._float = QLabel('', self)
        self._float.setStyleSheet('color: #c0564f; font-size: 12px;')
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.addWidget(self._name)
        lay.addWidget(self._qi)
        lay.addWidget(self._neili)
        lay.addWidget(self._float)

    def update_snapshot(self, data):
        self._name.setText(str(data.get('name', data.get('id', '?'))))
        qi, qimax = float(data.get('qi') or 0), float(data.get('qiMax') or 0)
        ne, nemax = float(data.get('neili') or 0), float(data.get('neiliMax') or 0)
        self._qi.setValue(0 if qimax <= 0 else int(round(100 * max(0, min(qi / qimax, 1)))))
        self._neili.setValue(0 if nemax <= 0 else int(round(100 * max(0, min(ne / nemax, 1)))))
        if data.get('floatText'):
            self._float.setText(str(data['floatText']))

    def qi_pct(self):
        return self._qi.value()

    def name(self):
        return self._name.text()


class FightView(QWidget):
    """战斗演出视图：接收快照队列，按节奏回放；可 1x/2x/跳过/自动。"""
    finished = pyqtSignal(dict)      # 结算快照
    frame_shown = pyqtSignal(int)    # 已展示帧号

    def __init__(self, parent=None):
        super().__init__(parent)
        self._queue = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._speed = 1
        self._auto = False
        self._final = None
        self._last_qi = {}
        self._shown_frames = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(6)
        self.action_lbl = QLabel('准备战斗…', self)
        self.action_lbl.setStyleSheet('font-size: 15px; color: #e8e4d8;')
        root.addWidget(self.action_lbl)

        self.cards = QGridLayout()
        for i in range(2):
            card = FighterCard(self)
            self.cards.addWidget(card, 0, i)
        root.addLayout(self.cards, 1)
        self.log = RichText(self)
        self.log.setMaximumHeight(140)
        root.addWidget(self.log)

        ctrl = QHBoxLayout()
        self.btn_1x = QPushButton('1x', self)
        self.btn_2x = QPushButton('2x', self)
        self.btn_auto = QPushButton('自动', self)
        self.btn_skip = QPushButton('跳过', self)
        self.status = QLabel('帧 0 · 事件 0', self)
        self.status.setStyleSheet('color: #9aa0ab;')
        for b in (self.btn_1x, self.btn_2x, self.btn_auto, self.btn_skip):
            ctrl.addWidget(b)
        ctrl.addWidget(self.status, 1)
        root.addLayout(ctrl)

        self.btn_1x.clicked.connect(lambda: self.set_speed(1))
        self.btn_2x.clicked.connect(lambda: self.set_speed(2))
        self.btn_auto.clicked.connect(self.toggle_auto)
        self.btn_skip.clicked.connect(self.skip)
        self._timer.start(120)

    # ---- 数据输入（主线程，由 UiBridge 派发） ----
    def push_snapshot(self, snap):
        """入队一帧快照；done=True 的帧不直接展示，仅记结算。"""
        if not isinstance(snap, dict):
            return
        if snap.get('done'):
            self._final = snap
            return
        self._queue.append(snap)

    def set_result(self, result_snap):
        """后台战斗结束的结算快照（winner/result/playersStatus）。"""
        self._final = dict(result_snap or {})

    # ---- 控制 ----
    def set_speed(self, speed):
        self._speed = 2 if int(speed) == 2 else 1
        self.btn_1x.setEnabled(self._speed != 1)
        self.btn_2x.setEnabled(self._speed != 2)

    def toggle_auto(self):
        self._auto = not self._auto
        self.btn_auto.setText('自动(开)' if self._auto else '自动')

    def skip(self):
        """跳过：清空未展示帧，直接出结算（不等待逻辑跑完）。"""
        self._queue.clear()
        self._emit_finish()

    def _emit_finish(self):
        if self._final is None:
            return
        final = dict(self._final)
        self._timer.stop()
        self.finished.emit(final)

    # ---- 节奏驱动 ----
    def _tick(self):
        # 每 tick 展示 speed 帧（2x 时一次取两帧）
        for _ in range(self._speed):
            if not self._queue:
                if self._final is not None:
                    self._emit_finish()
                return
            snap = self._queue.pop(0)
            self._show_frame(snap)

    def _show_frame(self, snap):
        players = snap.get('players') or []
        for i, p in enumerate(players):
            if i >= len(self.cards):
                break
            card = self.cards.itemAt(i).widget()
            if card is None:
                continue
            pid = str(p.get('id', i))
            prev = self._last_qi.get(pid)
            cur = float(p.get('qi') or 0)
            data = dict(p)
            if prev is not None and cur < prev:
                data['floatText'] = '-%s' % _fmt(prev - cur)
            else:
                data['floatText'] = ''
            card.update_snapshot(data)
            self._last_qi[pid] = cur
        frame = int(snap.get('frame') or 0)
        ev = int(snap.get('eventCount') or 0)
        self.action_lbl.setText(snap.get('actionText') or '交手中…')
        self.status.setText('帧 %d · 事件 %d' % (frame, ev))
        self.log.append_line('帧 %d · 气血 %s' % (
            frame, ' / '.join(_fmt(p.get('qi', 0)) for p in players)), color='#9aa0ab')
        self._shown_frames += 1
        self.frame_shown.emit(frame)

    # ---- 状态查询（自检用） ----
    def pending(self):
        return len(self._queue)

    def shown_frames(self):
        return self._shown_frames

    def speed(self):
        return self._speed

    def is_auto(self):
        return self._auto

    def has_result(self):
        return self._final is not None
