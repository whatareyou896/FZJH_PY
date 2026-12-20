# -*- coding: utf-8 -*-
"""pc_client/ui/panels/dream_panel.py —— 梦境面板（UI-05D）

数据由宿主从原版 ``DreamSystem:createMap(floor)`` 注入：
``set_floor(floor, room_count, rooms, max_floor)``。切层经
``floor_requested(floor)`` 回调宿主调原版建层，本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class DreamPanel(QWidget):
    """梦境楼层 + 房间列表 + 切层入口。"""

    floor_requested = pyqtSignal(int)      # floor

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._floor = None
        self._rooms = []
        self._max_floor = 0
        self._selected = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.floor_lbl = QLabel('梦境：未进入', self)
        right.addWidget(self.floor_lbl)
        btns = QHBoxLayout()
        self.btn_enter = QPushButton('进入第1层', self)
        self.btn_next = QPushButton('下一层', self)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_next)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_enter.clicked.connect(lambda: self.floor_requested.emit(1))
        self.btn_next.clicked.connect(self._on_next)

    # ---- 数据注入 ----
    def set_floor(self, floor, room_count, rooms=None, max_floor=0):
        self._floor = int(floor or 0)
        self._rooms = list(rooms or [])
        self._max_floor = int(max_floor or 0)
        self.list.clear()
        for r in self._rooms:
            self.list.addItem(str(r))
        self.floor_lbl.setText('梦境：第%s层  房间 %s  最高 %s 层' % (
            self._floor, room_count, self._max_floor))
        self.detail.clear()
        self.detail.append_line('当前层：%s' % self._floor)
        if self._rooms:
            pm = self._icons.map_thumb()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def floor_info(self):
        return {'floor': self._floor, 'rooms': list(self._rooms), 'max_floor': self._max_floor}

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_map_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self._rooms):
            self._selected = self._rooms[row]
            self.detail.clear()
            self.detail.append_line('房间：%s' % self._selected)

    def selected_room(self):
        return self._selected

    def _on_next(self):
        nxt = (self._floor or 0) + 1
        if self._max_floor and nxt > self._max_floor:
            nxt = self._max_floor
        self.floor_requested.emit(max(1, nxt))
