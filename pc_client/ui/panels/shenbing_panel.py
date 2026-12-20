# -*- coding: utf-8 -*-
"""pc_client/ui/panels/shenbing_panel.py —— 神兵面板（UI-05A · 武学养成）

数据由宿主从原版 ``ShenBingEffct`` / ``script.others.godweapon`` 注入：
``set_effects([{id,name,specialnumber,...}])`` + ``set_equipped(dict)``。
「装备神兵」经 ``equip_requested(item_id)`` 回调宿主调原版模型
（写 ``_shenbingCache`` + ``equips.weapon`` → ``final_attr('atk')`` 变化），
本面板不重写业务逻辑，只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class ShenBingPanel(QWidget):
    """神兵特效表 + 已装备神兵 + 装备入口。"""

    equip_requested = pyqtSignal(str)     # item_id
    unequip_requested = pyqtSignal()

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._effects = []
        self._equipped = None
        self._selected = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)   # 无资源时空=纯文本降级
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.equipped_lbl = QLabel('已装备：无', self)
        right.addWidget(self.equipped_lbl)
        btns = QHBoxLayout()
        self.btn_equip = QPushButton('装备神兵', self)
        self.btn_unequip = QPushButton('卸下', self)
        btns.addWidget(self.btn_equip)
        btns.addWidget(self.btn_unequip)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_equip.clicked.connect(self._on_equip)
        self.btn_unequip.clicked.connect(self._on_unequip)

    # ---- 数据注入 ----
    def set_effects(self, effects):
        """effects: [{id,name,specialnumber,specialid,...}]（原版特效表）。"""
        self._effects = list(effects or [])
        self.list.clear()
        for e in self._effects:
            self.list.addItem('%s  %s  (%s)' % (
                e.get('specialid', e.get('id', '?')),
                e.get('name', e.get('specialnumber', '')),
                e.get('specialnumber', '')))
        if self._effects:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def effects(self):
        return list(self._effects)

    def set_equipped(self, info):
        self._equipped = info
        if info:
            self.equipped_lbl.setText('已装备：%s' % (
                info.get('name', info.get('id', '神兵'))))
        else:
            self.equipped_lbl.setText('已装备：无')

    def equipped(self):
        return dict(self._equipped or {})

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_effect_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        row = self.list.row(item)
        if row < 0 or row >= len(self._effects):
            return
        self._selected = self._effects[row]
        e = self._selected
        self.detail.clear()
        for k in ('specialid', 'specialnumber', 'name', 'desc', 'value'):
            if k in e:
                self.detail.append_line('%s：%s' % (k, e[k]))

    def selected_effect(self):
        return dict(self._selected or {})

    def _on_equip(self):
        e = self._selected or (self._effects[0] if self._effects else None)
        if e:
            self.equip_requested.emit(str(e.get('id', e.get('specialid', ''))))

    def _on_unequip(self):
        self.unequip_requested.emit()
