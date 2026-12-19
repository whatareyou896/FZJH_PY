# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/bag_grid.py —— 背包格子网格（图标 + 数量角标 + 品质边框）（UI-01）"""
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtWidgets import QFrame, QGridLayout, QLabel, QWidget, QSizePolicy

from ui.theme import RARITY_COLORS


class BagCell(QFrame):
    """单个格子。item dict: {id, icon, count, rarity(0-4), name}"""
    clicked = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('BagCell')
        self.setFixedSize(64, 64)
        self._item = None
        self._icon = QLabel('', self)
        self._icon.setAlignment(Qt.AlignCenter)
        self._icon.setGeometry(0, 8, 64, 40)
        self._icon.setStyleSheet('font-size: 22px; background: transparent; border: none;')
        self._count = QLabel('', self)
        self._count.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self._count.setGeometry(30, 44, 30, 16)
        self._count.setStyleSheet('color: #e8e4d8; font-size: 12px; background: transparent; border: none;')
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def set_item(self, item):
        self._item = item
        rarity = 0
        if item:
            self._icon.setText(str(item.get('icon') or '·'))
            n = item.get('count')
            self._count.setText('' if not n else str(n))
            self.setToolTip(str(item.get('name') or item.get('id') or ''))
            rarity = int(item.get('rarity') or 0)
        else:
            self._icon.setText('')
            self._count.setText('')
            self.setToolTip('')
        rarity = max(0, min(rarity, len(RARITY_COLORS) - 1))
        self.setStyleSheet(
            'QFrame#BagCell { background-color: #26292f; border: 1px solid %s; '
            'border-radius: 4px; }' % RARITY_COLORS[rarity])

    def item(self):
        return self._item

    def mousePressEvent(self, event):
        # event=None 允许无头测试模拟点击
        if event is None:
            if self._item is not None:
                self.clicked.emit(self._item)
            return
        if event.button() == Qt.LeftButton and self._item is not None:
            self.clicked.emit(self._item)
        super().mousePressEvent(event)


class BagGrid(QWidget):
    """格子网格：set_items(list, columns) 重建格子；clicked(item) 信号转发。"""
    clicked = pyqtSignal(object)

    def __init__(self, columns=6, parent=None):
        super().__init__(parent)
        self._columns = columns
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._cells = []

    def set_items(self, items, columns=None):
        items = list(items or [])
        if columns:
            self._columns = int(columns)
        # 清旧格子
        while self._layout.count():
            it = self._layout.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        self._cells = []
        for idx, item in enumerate(items):
            cell = BagCell(self)
            cell.set_item(item)
            cell.clicked.connect(self.clicked.emit)
            self._layout.addWidget(cell, idx // self._columns, idx % self._columns)
            self._cells.append(cell)

    def cells(self):
        return list(self._cells)

    def cell_count(self):
        return len(self._cells)
