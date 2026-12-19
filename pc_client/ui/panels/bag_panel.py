# -*- coding: utf-8 -*-
"""pc_client/ui/panels/bag_panel.py —— 背包装备面板（UI-02）

数据由宿主从原版 item/Role 模型注入：``set_items([{id,name,icon,count,rarity,equipped}])``、
``set_equips({'weapon': itemId, ...})``。穿脱经 ``equip_requested(item_id, slot)`` /
``unequip_requested(slot)`` 回调宿主调原版 role:setEquipByName，不重写业务逻辑。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.widgets.bag_grid import BagGrid
from ui.widgets.rich_text import RichText


class BagPanel(QWidget):
    """背包格子 + 详情 + 装备槽；操作走回调交宿主调原版模型。"""
    equip_requested = pyqtSignal(str, str)   # (item_id, slot)
    unequip_requested = pyqtSignal(str)      # slot

    SLOTS = ['weapon', 'head', 'body', 'feet', 'hand']

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items = []
        self._equips = {}
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        self.grid = BagGrid(columns=6)
        left.addWidget(self.grid)
        self.grid.clicked.connect(self._on_cell_clicked)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.slot_list = QListWidget(self)
        right.addWidget(self.slot_list, 1)
        buttons = QHBoxLayout()
        self.btn_equip = QPushButton('装备', self)
        self.btn_unequip = QPushButton('卸下', self)
        buttons.addWidget(self.btn_equip)
        buttons.addWidget(self.btn_unequip)
        right.addLayout(buttons)
        root.addLayout(right, 1)

        self.btn_equip.clicked.connect(self._on_equip)
        self.btn_unequip.clicked.connect(self._on_unequip)
        self.slot_list.itemClicked.connect(lambda _: None)
        self._selected = None

    # ---- 数据 ----
    def set_items(self, items):
        self._items = list(items or [])
        self.grid.set_items(self._items, columns=6)

    def set_equips(self, equips):
        self._equips = dict(equips or {})
        self.slot_list.clear()
        for slot in self.SLOTS:
            item = self._equips.get(slot)
            self.slot_list.addItem('%s: %s' % (slot, item.get('name') if isinstance(item, dict) else (item or '空')))

    def items(self):
        return list(self._items)

    def cell_count(self):
        return self.grid.cell_count()

    def equips(self):
        return dict(self._equips)

    def _on_cell_clicked(self, item):
        self._selected = item
        self.detail.clear()
        self.detail.append_line('名称：%s' % item.get('name', item.get('id')), color='#c9a86a', bold=True)
        self.detail.append_line('ID：%s' % item.get('id'))
        self.detail.append_line('数量：%s' % item.get('count', 1))
        self.detail.append_line('类型：%s' % item.get('type', '?'))

    def _on_equip(self):
        if self._selected is not None:
            self.equip_requested.emit(str(self._selected.get('id')), 'weapon')

    def _on_unequip(self):
        row = self.slot_list.currentRow()
        if 0 <= row < len(self.SLOTS):
            self.unequip_requested.emit(self.SLOTS[row])
