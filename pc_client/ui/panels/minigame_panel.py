# -*- coding: utf-8 -*-
"""pc_client/ui/panels/minigame_panel.py —— 小游戏入口面板（UI-05E）

数据由宿主从原版 ``script.miniGame.*`` 配置表注入：
``set_games(games)``（[{key, name, count}, ...]）。「进入小游戏」经
``game_requested(key)`` 回调宿主，本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class MiniGamePanel(QWidget):
    """小游戏列表（钓鱼/拼图/题库）+ 进入入口。"""

    game_requested = pyqtSignal(str)       # game key

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._games = []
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
        self.count_lbl = QLabel('小游戏：0', self)
        right.addWidget(self.count_lbl)
        self.btn_enter = QPushButton('进入小游戏', self)
        self.btn_enter.clicked.connect(self._on_enter)
        right.addWidget(self.btn_enter)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_games(self, games):
        """games: [{key,name,count}, ...]（script.miniGame.* 配置表）。"""
        self._games = list(games or [])
        self.list.clear()
        for gm in self._games:
            self.list.addItem('%s  (%s 项)' % (gm.get('name', gm.get('key', '?')),
                                              gm.get('count', 0)))
        self.count_lbl.setText('小游戏：%d' % len(self._games))
        if self._games:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def games(self):
        return list(self._games)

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
        if 0 <= row < len(self._games):
            self._selected = self._games[row]
            self.detail.clear()
            for k, v in self._selected.items():
                self.detail.append_line('%s：%s' % (k, v))

    def selected_game(self):
        return dict(self._selected or {})

    def _on_enter(self):
        gm = self._selected or (self._games[0] if self._games else None)
        if gm:
            self.game_requested.emit(str(gm.get('key', '')))
