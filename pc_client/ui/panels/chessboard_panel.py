# -*- coding: utf-8 -*-
"""pc_client/ui/panels/chessboard_panel.py —— 象棋面板（UI-05E）

数据由宿主从原版 ``FondDreamResManager`` / ``script.nanke.dreamworld.qipanbiao`` 注入：
``set_boards(boards)``（棋局列表 [{id,name,...}]）+ ``set_events(events)``。
「进入棋局」经 ``board_requested(board_id)`` 回调宿主调原版模型，本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class ChessboardPanel(QWidget):
    """棋局列表 + 棋局详情 + 进入入口。"""

    board_requested = pyqtSignal(str)      # board_id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._boards = []
        self._events = []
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
        self.count_lbl = QLabel('棋局：0', self)
        right.addWidget(self.count_lbl)
        self.btn_enter = QPushButton('进入棋局', self)
        self.btn_enter.clicked.connect(self._on_enter)
        right.addWidget(self.btn_enter)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_boards(self, boards):
        """boards: [{id,name,desc,...}]（qipanbiao 棋盘属性）。"""
        self._boards = list(boards or [])
        self.list.clear()
        for bd in self._boards:
            self.list.addItem('%s  %s' % (bd.get('id', '?'), bd.get('name', '')))
        self.count_lbl.setText('棋局：%d' % len(self._boards))
        if self._boards:
            pm = self._icons.map_thumb()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def boards(self):
        return list(self._boards)

    def set_events(self, events):
        self._events = list(events or [])

    def events(self):
        return list(self._events)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self._boards):
            self._selected = self._boards[row]
            self.detail.clear()
            for k, v in self._selected.items():
                self.detail.append_line('%s：%s' % (k, v))

    def selected_board(self):
        return dict(self._selected or {})

    def _on_enter(self):
        bd = self._selected or (self._boards[0] if self._boards else None)
        if bd:
            self.board_requested.emit(str(bd.get('id', '')))
