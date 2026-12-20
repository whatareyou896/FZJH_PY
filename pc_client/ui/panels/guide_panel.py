# -*- coding: utf-8 -*-
"""pc_client/ui/panels/guide_panel.py —— 引导面板（UI-05G）

数据由宿主从原版 ``GuideSystem`` + ``script.fenjiyindao.fenjiyindaozu`` 注入：
``set_guide(groups)``（引导组）+ ``set_progress(all_n, finish_n, curr_n)``。
「查看引导」经 ``guide_requested(group)`` 回调宿主，本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class GuidePanel(QWidget):
    """引导组列表 + 进度 + 查看入口。"""

    guide_requested = pyqtSignal(str)      # group key

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._groups = []
        self._progress = {}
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
        self.progress_lbl = QLabel('进度：全部 0 / 完成 0 / 进行 0', self)
        right.addWidget(self.progress_lbl)
        self.btn_view = QPushButton('查看引导', self)
        self.btn_view.clicked.connect(self._on_view)
        right.addWidget(self.btn_view)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_groups(self, groups):
        """groups: [group_key, ...]（fenjiyindaozu Sheet1 顶层键）。"""
        self._groups = list(groups or [])
        self.list.clear()
        for g in self._groups:
            self.list.addItem(str(g))
        if self._groups:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def groups(self):
        return list(self._groups)

    def set_progress(self, all_n=0, finish_n=0, curr_n=0):
        self._progress = {'all': all_n, 'finish': finish_n, 'curr': curr_n}
        self.progress_lbl.setText('进度：全部 %s / 完成 %s / 进行 %s' % (
            all_n, finish_n, curr_n))
        self.detail.clear()
        self.detail.append_line('全部引导：%s' % all_n)
        self.detail.append_line('已完成：%s' % finish_n)
        self.detail.append_line('进行中：%s' % curr_n)

    def progress(self):
        return dict(self._progress)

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

    def selected_group(self):
        return self._selected

    def _on_view(self):
        g = self._selected or (self._groups[0] if self._groups else None)
        if g:
            self.guide_requested.emit(str(g))
