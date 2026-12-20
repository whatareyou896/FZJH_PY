# -*- coding: utf-8 -*-
"""pc_client/ui/panels/fistfoot_panel.py —— 拳脚天赋面板（UI-05A · 武学养成）

数据由宿主从原版 ``FistFootSystem`` / ``FistFootResManager`` 注入：
``set_talents(dict)``（accpoint/feelPoint/characterPoint/guajiInfo/branchInfo）
+ ``set_branches(ids)``。加点经 ``add_point_requested(field)`` 回调宿主调
原版模型（``FistFootSystem`` 字段写回），面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class FistFootPanel(QWidget):
    """拳脚天赋字段 + 分支资源 + 加点入口。"""

    add_point_requested = pyqtSignal(str)   # field: accpoint/feelPoint/characterPoint

    POINT_FIELDS = ('accpoint', 'feelPoint', 'characterPoint')
    FIELD_CN = {'accpoint': '精准', 'feelPoint': '感悟', 'characterPoint': '特性'}

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._talents = {}
        self._branches = []
        self._selected_branch = None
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
        self.state_lbl = QLabel('状态：未在修行', self)
        right.addWidget(self.state_lbl)
        btns = QHBoxLayout()
        for field in self.POINT_FIELDS:
            b = QPushButton('+%s' % self.FIELD_CN[field], self)
            b.clicked.connect(lambda _=False, f=field: self.add_point_requested.emit(f))
            btns.addWidget(b)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

    # ---- 数据注入 ----
    def set_talents(self, talents):
        """talents: {accpoint, feelPoint, characterPoint, guajiInfo, branchInfo}。"""
        self._talents = dict(talents or {})
        lines = []
        for f in self.POINT_FIELDS:
            lines.append('%s：%s' % (self.FIELD_CN[f], self._talents.get(f, 0)))
        self.detail.clear()
        for line in lines:
            self.detail.append_line(line)
        guaji = self._talents.get('guajiInfo')
        self.state_lbl.setText('状态：%s' % ('修行中' if guaji else '未在修行'))
        if self._talents:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def talents(self):
        return dict(self._talents)

    def set_branches(self, ids):
        """ids: [10010, ...]（FistFootResManager 分支 id）。"""
        self._branches = list(ids or [])
        self.list.clear()
        for bid in self._branches:
            self.list.addItem('分支 %s' % bid)
        for bid in self._branches:
            self.detail.append_line('分支 %s 可查' % bid)

    def branches(self):
        return list(self._branches)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def _on_select(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self._branches):
            self._selected_branch = self._branches[row]

    def selected_branch(self):
        return self._selected_branch
