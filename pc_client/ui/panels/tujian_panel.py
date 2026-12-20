# -*- coding: utf-8 -*-
"""pc_client/ui/panels/tujian_panel.py —— 图鉴/成就面板（UI-05E）

数据由宿主从原版 ``TuJianUtil`` / ``script.others.tujian`` 注入：
``set_categories(cats)``（图鉴分类）+ ``set_entries(entries)``（成就条目）+ ``set_unlock(pts)``。
「查看图鉴」经 ``view_requested(index)`` 回调宿主调原版 TuJianUtil，
本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class TuJianPanel(QWidget):
    """图鉴分类 + 成就条目 + 解锁点 + 查看入口。"""

    view_requested = pyqtSignal(str)       # category key（如 'jian'）

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._cats = []
        self._entries = []
        self._unlock = []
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
        self.unlock_lbl = QLabel('解锁点：0', self)
        right.addWidget(self.unlock_lbl)
        self.btn_view = QPushButton('查看图鉴', self)
        self.btn_view.clicked.connect(self._on_view)
        right.addWidget(self.btn_view)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_categories(self, cats):
        """cats: [(index,name), ...]（TuJianUtil:getTujianIndexArray）。"""
        self._cats = list(cats or [])
        self.list.clear()
        for idx, name in self._cats:
            self.list.addItem('%s  %s' % (idx, name))
        if self._cats:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def categories(self):
        return list(self._cats)

    def set_entries(self, entries):
        """entries: [{achievement, achievementId, point}, ...]。"""
        self._entries = list(entries or [])
        self.detail.clear()
        for e in self._entries[:40]:
            self.detail.append_line('%s：%s（%s 点）' % (
                e.get('achievement', '?'), e.get('achievementId', ''), e.get('point', 0)))

    def entries(self):
        return list(self._entries)

    def set_unlock(self, pts):
        self._unlock = list(pts or [])
        self.unlock_lbl.setText('解锁点：%d' % len(self._unlock))

    def unlock_points(self):
        return list(self._unlock)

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
        if 0 <= row < len(self._cats):
            self._selected = self._cats[row][0]

    def selected_category(self):
        return self._selected

    def _on_view(self):
        idx = self._selected if self._selected is not None else (
            self._cats[0][0] if self._cats else None)
        if idx is not None:
            self.view_requested.emit(str(idx))
