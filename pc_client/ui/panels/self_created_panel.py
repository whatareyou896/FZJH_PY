# -*- coding: utf-8 -*-
"""pc_client/ui/panels/self_created_panel.py —— 自创武学面板（UI-05A · 武学养成）

数据由宿主从原版 ``SkillCreator`` / ``ZhaoCreator`` 注入：
``set_skill_types(types)`` + ``set_zhaos(zhaos)``。创建/编辑经
``create_skill_requested(template_id)`` / ``create_zhao_requested(index)``
回调宿主调原版模型（ZhaoCreator setters → 序列化），本面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class SelfCreatedPanel(QWidget):
    """自创武学类型 + 招式表 + 创建入口。"""

    create_skill_requested = pyqtSignal(int)   # template_id
    create_zhao_requested = pyqtSignal(int)    # index

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._types = []
        self._zhaos = []
        self._selected_type = None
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
        self.template_lbl = QLabel('模板：无', self)
        right.addWidget(self.template_lbl)
        btns = QHBoxLayout()
        self.btn_skill = QPushButton('创建武学', self)
        self.btn_zhao = QPushButton('创建招式', self)
        btns.addWidget(self.btn_skill)
        btns.addWidget(self.btn_zhao)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_skill.clicked.connect(self._on_create_skill)
        self.btn_zhao.clicked.connect(self._on_create_zhao)

    # ---- 数据注入 ----
    def set_skill_types(self, types):
        """types: [{id,name,...}]（SkillCreator:getSkillFirstTypeList）。"""
        self._types = list(types or [])
        self.list.clear()
        for t in self._types:
            self.list.addItem('%s  %s' % (t.get('id', '?'), t.get('name', '')))
        if self._types:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def skill_types(self):
        return list(self._types)

    def set_zhaos(self, zhaos):
        """zhaos: [{index,name,lv,quality,zhao_id,...}]。"""
        self._zhaos = list(zhaos or [])
        self.detail.clear()
        for z in self._zhaos:
            self.detail.append_line('招式%s：%s  Lv%s  品质%s' % (
                z.get('index', '?'), z.get('name', ''), z.get('lv', 0), z.get('quality', 0)))

    def zhaos(self):
        return list(self._zhaos)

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
        if row < 0 or row >= len(self._types):
            return
        self._selected_type = self._types[row]
        t = self._selected_type
        self.template_lbl.setText('模板：%s' % t.get('name', t.get('id', '?')))

    def selected_type(self):
        return dict(self._selected_type or {})

    def _on_create_skill(self):
        t = self._selected_type or (self._types[0] if self._types else None)
        if t:
            self.create_skill_requested.emit(int(t.get('id', 0)))

    def _on_create_zhao(self):
        self.create_zhao_requested.emit(1)
