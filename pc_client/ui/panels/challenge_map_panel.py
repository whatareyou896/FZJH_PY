# -*- coding: utf-8 -*-
"""pc_client/ui/panels/challenge_map_panel.py —— 挑战地图面板（UI-05D）

数据由宿主从原版 ``ChallengeMapBuilder`` 注入：
``set_map(id, room_count, entry_room, rooms)``。切换房间经
``room_requested(room_id)`` 回调宿主调原版 ``getRoom``，本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class ChallengeMapPanel(QWidget):
    """挑战图房间列表 + 入口房间 + 房间查询入口。"""

    map_requested = pyqtSignal(str)        # map_id
    room_requested = pyqtSignal(str)       # room_id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._map_id = None
        self._rooms = []
        self._entry = None
        self._selected = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)   # 无资源空=纯文本降级
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.info_lbl = QLabel('挑战图：未加载', self)
        right.addWidget(self.info_lbl)
        btns = QHBoxLayout()
        self.btn_build = QPushButton('建图', self)
        self.btn_room = QPushButton('查房间', self)
        btns.addWidget(self.btn_build)
        btns.addWidget(self.btn_room)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_build.clicked.connect(self._on_build)
        self.btn_room.clicked.connect(self._on_room)

    # ---- 数据注入 ----
    def set_map(self, map_id, room_count, entry_room, rooms=None):
        self._map_id = str(map_id or '')
        self._entry = entry_room
        self._rooms = list(rooms or [])
        self.list.clear()
        for r in self._rooms:
            self.list.addItem(str(r))
        self.info_lbl.setText('挑战图：%s  房间数 %s  入口 %s' % (
            self._map_id, room_count, self._entry))
        if self._rooms:
            pm = self._icons.map_thumb()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def map_info(self):
        return {'id': self._map_id, 'entry': self._entry, 'rooms': list(self._rooms)}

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
            self.detail.append_line('入口房间：%s' % self._entry)

    def selected_room(self):
        return self._selected

    def _on_build(self):
        if self._map_id:
            self.map_requested.emit(self._map_id)

    def _on_room(self):
        rid = self._selected or self._entry
        if rid is not None:
            self.room_requested.emit(str(rid))
