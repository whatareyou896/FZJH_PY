# -*- coding: utf-8 -*-
"""pc_client/ui/panels/title_skin_panel.py —— 称号/外观面板（UI-05G）

数据由宿主从原版 ``RoleExtraTitleSystem`` / ``HouseSkin`` 注入：
``set_titles(titles)`` + ``set_title_state(owned, equipped)`` + ``set_skin(skin_id)``。
「装备称号」经 ``title_requested(title_id)``、「切换皮肤」经 ``skin_requested(skin_id)``
回调宿主调原版模型（写回读回），本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class TitleSkinPanel(QWidget):
    """称号列表 + 装备状态 + 皮肤 + 写回入口（QA② 写回读回）。"""

    title_requested = pyqtSignal(str)      # title_id
    skin_requested = pyqtSignal(str)       # skin_id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._titles = []
        self._title_state = {}
        self._skin = None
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
        self.title_lbl = QLabel('已装备称号：无', self)
        right.addWidget(self.title_lbl)
        self.skin_lbl = QLabel('当前皮肤：default', self)
        right.addWidget(self.skin_lbl)
        btns = QHBoxLayout()
        self.btn_title = QPushButton('装备称号', self)
        self.btn_skin = QPushButton('切换皮肤', self)
        btns.addWidget(self.btn_title)
        btns.addWidget(self.btn_skin)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_title.clicked.connect(self._on_title)
        self.btn_skin.clicked.connect(self._on_skin)

    # ---- 数据注入 ----
    def set_titles(self, titles):
        """titles: [title_id, ...]（称号资源表）。"""
        self._titles = [str(t) for t in (titles or [])]
        self.list.clear()
        for t in self._titles[:60]:
            self.list.addItem(t)
        if self._titles:
            pm = self._icons.avatar()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def titles(self):
        return list(self._titles)

    def set_title_state(self, owned, equipped=None):
        """owned: 已拥有称号 id 集合；equipped: 当前称号。"""
        self._title_state = {'owned': list(owned or []), 'equipped': equipped}
        self.title_lbl.setText('已装备称号：%s' % (equipped or '无'))
        self.detail.clear()
        self.detail.append_line('已拥有称号：%d 个' % len(self._title_state['owned']))

    def title_state(self):
        return dict(self._title_state)

    def set_skin(self, skin_id):
        self._skin = skin_id
        self.skin_lbl.setText('当前皮肤：%s' % skin_id)

    def skin(self):
        return self._skin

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

    def selected_title(self):
        return self._selected

    def _on_title(self):
        t = self._selected or (self._titles[0] if self._titles else None)
        if t:
            self.title_requested.emit(str(t))

    def _on_skin(self):
        self.skin_requested.emit(str(self._skin or 'default'))
