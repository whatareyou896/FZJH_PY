# -*- coding: utf-8 -*-
"""pc_client/ui/panels/inherit_panel.py —— 传承面板（UI-05D）

数据由宿主从原版 ``Inherit`` / 角色 ``nextRole`` 字段注入：
``set_inherit(info)``（inheritCount/heir/nextRole 等）。「创建传承角色」经
``create_senior_requested()`` 回调宿主调原版 ``Inherit:createSeniorRole``，
本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class InheritPanel(QWidget):
    """传承信息 + nextRole 档案展示 + 创建传承角色入口。"""

    create_senior_requested = pyqtSignal()

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._info = {}
        self._icons = AssetIcons()

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        root.addWidget(self.icon_lbl)
        self.title_lbl = QLabel('传承 · 后辈档案', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 16px;')
        root.addWidget(self.title_lbl)
        self.detail = RichText(self)
        root.addWidget(self.detail, 1)
        self.next_lbl = QLabel('nextRole：无', self)
        root.addWidget(self.next_lbl)
        self.btn_create = QPushButton('创建传承角色', self)
        self.btn_create.clicked.connect(self.create_senior_requested.emit)
        root.addWidget(self.btn_create)
        self.result_lbl = QLabel('', self)
        root.addWidget(self.result_lbl)

    # ---- 数据注入 ----
    def set_inherit(self, info):
        """info: {inherit_count, heir, next_role:{name,lv,at}, ...}。"""
        self._info = dict(info or {})
        self.detail.clear()
        for k, cn in (('inherit_count', '传承次数'), ('heir', '后辈')):
            if k in self._info:
                self.detail.append_line('%s：%s' % (cn, self._info[k]))
        nr = self._info.get('next_role')
        if nr:
            self.next_lbl.setText('nextRole：%s  Lv%s' % (
                nr.get('name', '?'), nr.get('lv', 0)))
            pm = self._icons.avatar()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)
        else:
            self.next_lbl.setText('nextRole：无')

    def inherit_info(self):
        return dict(self._info)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()
