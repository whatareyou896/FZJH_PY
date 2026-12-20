# -*- coding: utf-8 -*-
"""pc_client/ui/panels/ranking_panel.py —— 排行面板（UI-05G）

数据由宿主从原版角色声望字段 / 私服 social_family 契约注入：
``set_ranking(entries, my_prestige)``。切换榜单经 ``rank_requested(rank_key)``
回调宿主，本面板只展示与发信号。

无独立排模型（QA 审计），按「可打开 + 合法空态 + 角色声望真实写回读回」降级。
图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class RankingPanel(QWidget):
    """榜单列表 + 我的声望 + 刷新入口。"""

    rank_requested = pyqtSignal(str)       # rank_key

    KEYS = ('prestige', 'intimacy', 'group')

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._entries = []
        self._my_prestige = 0
        self._selected = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        for k in self.KEYS:
            self.list.addItem(k)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.prestige_lbl = QLabel('我的声望：0', self)
        right.addWidget(self.prestige_lbl)
        self.btn_refresh = QPushButton('刷新排行', self)
        self.btn_refresh.clicked.connect(self._on_refresh)
        right.addWidget(self.btn_refresh)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_ranking(self, entries, my_prestige=0):
        """entries: [{name,value}, ...]；my_prestige: 角色声望。"""
        self._entries = list(entries or [])
        self._my_prestige = my_prestige
        self.detail.clear()
        for e in self._entries:
            self.detail.append_line('%s：%s' % (e.get('name', '?'), e.get('value', 0)))
        self.prestige_lbl.setText('我的声望：%s' % self._my_prestige)
        if self._entries:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def ranking(self):
        return list(self._entries)

    def my_prestige(self):
        return self._my_prestige

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        self._selected = item.text()

    def selected_rank(self):
        return self._selected

    def _on_refresh(self):
        self.rank_requested.emit(self._selected or self.KEYS[0])
