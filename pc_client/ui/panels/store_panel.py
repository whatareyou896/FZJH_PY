# -*- coding: utf-8 -*-
"""pc_client/ui/panels/store_panel.py —— 商店面板（UI-03）

数据由宿主从原版商店模型注入：``set_goods([{id,itemId,name,price,unit,count}])``。
购买经 ``buy_requested(goods_id)`` 回调宿主调原版购买入口（网络/模型），
不重写业务逻辑；购买结果经 ``set_result(text)`` 回填。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.rich_text import RichText
from ui.widgets.virtual_list import VirtualList


class StorePanel(QWidget):
    """商品虚拟列表 + 详情 + 购买按钮。"""
    buy_requested = pyqtSignal(str)   # goods_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._goods = []
        self._selected = None
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        left = QVBoxLayout()
        self.title_lbl = QLabel('商店货架（0）')
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        left.addWidget(self.title_lbl)
        self.list = VirtualList(self)
        self.list.clicked.connect(self._on_select)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标预览（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.btn_buy = QPushButton('购买', self)
        right.addWidget(self.btn_buy)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)
        self.btn_buy.clicked.connect(self._on_buy)

    def set_goods(self, goods):
        self._goods = list(goods or [])
        self._selected = None
        self.list.set_rows([self._row(g) for g in self._goods])
        self.title_lbl.setText('商店货架（%d）' % len(self._goods))
        self.detail.clear()

    def goods(self):
        return list(self._goods)

    def selected_goods(self):
        return self._selected

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        """宿主注入资源图标（INT-04）；None → 纯文本降级。"""
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    @staticmethod
    def _row(g):
        return '%s  %s ×%s  %s%s' % (g.get('name', g.get('id')), g.get('id'),
                                    g.get('count', 1), g.get('price', '?'),
                                    g.get('unit', ''))

    def _on_select(self, index):
        row = index.row()
        if 0 <= row < len(self._goods):
            g = self._goods[row]
            self._selected = g
            self.detail.clear()
            self.detail.append_line('商品：%s' % g.get('name', g.get('id')),
                                    color='#c9a86a', bold=True)
            self.detail.append_line('ID：%s' % g.get('id'))
            self.detail.append_line('物品：%s' % g.get('itemId', '?'))
            self.detail.append_line('价格：%s %s' % (g.get('price', '?'), g.get('unit', '')))

    def _on_buy(self):
        if self._selected is not None:
            self.buy_requested.emit(str(self._selected.get('id')))
