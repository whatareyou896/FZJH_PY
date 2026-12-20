# -*- coding: utf-8 -*-
"""pc_client/ui/panels/teacher_build_panel.py —— 师门建设面板（UI-05D）

数据由宿主从原版 ``TeacherBuildSystem`` 注入：
``set_build(info)``（familyId=youxia / gbpoint / reputation / taskNumDay）。
建设/捐献经 ``build_requested()`` / ``donate_requested()`` 回调宿主调原版模型，
本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class TeacherBuildPanel(QWidget):
    """师门建设信息 + 建设/捐献入口。"""

    build_requested = pyqtSignal()
    donate_requested = pyqtSignal()

    FIELDS = (('familyId', '师门'), ('gbpoint', '建设点'),
              ('reputation', '声望'), ('taskNumDay', '今日任务'))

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
        self.title_lbl = QLabel('师门建设', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 16px;')
        root.addWidget(self.title_lbl)
        self.detail = RichText(self)
        root.addWidget(self.detail, 1)
        btns = QHBoxLayout()
        self.btn_build = QPushButton('建设', self)
        self.btn_donate = QPushButton('捐献', self)
        btns.addWidget(self.btn_build)
        btns.addWidget(self.btn_donate)
        root.addLayout(btns)
        self.result_lbl = QLabel('', self)
        root.addWidget(self.result_lbl)

        self.btn_build.clicked.connect(self.build_requested.emit)
        self.btn_donate.clicked.connect(self.donate_requested.emit)

    # ---- 数据注入 ----
    def set_build(self, info):
        """info: {familyId, gbpoint, reputation, taskNumDay}（原版 TBS 字段）。"""
        self._info = dict(info or {})
        self.detail.clear()
        for k, cn in self.FIELDS:
            if k in self._info:
                self.detail.append_line('%s：%s' % (cn, self._info[k]))
        if self._info:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def build_info(self):
        return dict(self._info)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()
