# -*- coding: utf-8 -*-
"""pc_client/ui/panels/map_panel.py —— 地图/行动/挂机计时面板（UI-03）

数据由宿主从原版 Map/BaseMap 模型注入：``set_rooms([{id,name,step}])``、
``set_position(room_id)``。移动经 ``move_requested(room_id)`` 回调宿主调原版
getStep / addRoomRole，不重写业务逻辑。

挂机：``start_hangup(seconds)`` 启一个真实 QTimer 每 1s 递减剩余秒数
（``hangup_tick`` 信号逐秒发出，``hangup_finished`` 到点发出），到点由宿主
用原版 CalHangUpTaskRewards 结算，结果经 ``set_hangup_result(snapshot)`` 回填。
计时用真实 Qt 事件循环推进（offscreen 下由 QApplication.processEvents 驱动），
不依赖动画。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal, QTimer
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.rich_text import RichText
from ui.widgets.virtual_list import VirtualList


class MapPanel(QWidget):
    """地图节点 + 移动按钮 + 挂机计时（QTimer 真实推进）+ 产出提示。"""
    move_requested = pyqtSignal(str)      # room_id
    hangup_requested = pyqtSignal(int)    # seconds
    hangup_tick = pyqtSignal(int)         # remaining seconds
    hangup_finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rooms = []
        self._selected = None
        self._position = None
        self._hangup_total = 0
        self._hangup_left = 0
        self._hangup_result = None
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        left = QVBoxLayout()
        self.pos_lbl = QLabel('当前位置：无', self)
        self.pos_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        left.addWidget(self.pos_lbl)
        self.list = VirtualList(self)
        self.list.clicked.connect(self._on_select)
        left.addWidget(self.list, 1)
        self.btn_move = QPushButton('移动到此', self)
        left.addWidget(self.btn_move)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.map_lbl = QLabel('', self)   # 世界地图缩略图（无 assets 时纯文本降级）
        self.map_lbl.setFixedHeight(120)
        right.addWidget(self.map_lbl)
        self.hangup_lbl = QLabel('挂机：未开始', self)
        right.addWidget(self.hangup_lbl)
        row = QHBoxLayout()
        self.btn_hangup60 = QPushButton('挂机 60s', self)
        row.addWidget(self.btn_hangup60)
        right.addLayout(row)
        self.produce = RichText(self)
        right.addWidget(self.produce, 1)
        root.addLayout(right, 1)

        self.btn_move.clicked.connect(self._on_move)
        self.btn_hangup60.clicked.connect(self._on_hangup60)

    # ---- 数据 ----
    def set_rooms(self, rooms):
        self._rooms = list(rooms or [])
        self._selected = None
        self.list.set_rows([self._row(r) for r in self._rooms])

    def set_position(self, room_id):
        self._position = room_id
        self.pos_lbl.setText('当前位置：%s' % room_id)

    def position(self):
        return self._position

    def rooms(self):
        return list(self._rooms)

    def set_hangup_result(self, snapshot):
        """宿主回填原版挂机产出：{'pot':x,'exp':y,'seconds':60,...}。"""
        self._hangup_result = dict(snapshot or {})
        self.produce.clear()
        self.produce.append_line('挂机产出（%ss）' % self._hangup_result.get('seconds', 0),
                                 color='#c9a86a', bold=True)
        for k in ('pot', 'exp'):
            if k in self._hangup_result:
                self.produce.append_line('%s：%s' % (k, self._hangup_result[k]))
        for line in self._hangup_result.get('lines', []):
            self.produce.append_line(str(line))

    def hangup_result(self):
        return dict(self._hangup_result or {})

    def set_map_pixmap(self, pixmap):
        """宿主注入世界地图缩略图（INT-04）；None → 纯文本降级。"""
        if pixmap is not None:
            self.map_lbl.setPixmap(pixmap)
        else:
            self.map_lbl.clear()

    # ---- 挂机计时（真实 QTimer 推进）----
    def start_hangup(self, seconds):
        self._hangup_total = int(seconds)
        self._hangup_left = int(seconds)
        self.hangup_lbl.setText('挂机中：剩余 %ds / 共 %ds' % (self._hangup_left, self._hangup_total))
        self._timer.start()

    def stop_hangup(self):
        self._timer.stop()

    def hangup_remaining(self):
        return self._hangup_left

    def hangup_running(self):
        return self._timer.isActive()

    def _on_tick(self):
        self._hangup_left = max(0, self._hangup_left - 1)
        self.hangup_lbl.setText('挂机中：剩余 %ds / 共 %ds' % (self._hangup_left, self._hangup_total))
        self.hangup_tick.emit(self._hangup_left)
        if self._hangup_left <= 0:
            self._timer.stop()
            self.hangup_lbl.setText('挂机完成：共 %ds' % self._hangup_total)
            self.hangup_finished.emit()

    # ---- 交互 ----
    @staticmethod
    def _row(r):
        return '%s  %s  (距离 %s)' % (r.get('name', r.get('id')), r.get('id'),
                                   r.get('step', '?'))

    def _on_select(self, index):
        row = index.row()
        if 0 <= row < len(self._rooms):
            self._selected = self._rooms[row]

    def _on_move(self):
        if self._selected is not None:
            self.move_requested.emit(str(self._selected.get('id')))

    def _on_hangup60(self):
        self.hangup_requested.emit(60)
