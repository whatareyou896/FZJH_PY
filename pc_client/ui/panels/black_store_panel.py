# -*- coding: utf-8 -*-
"""pc_client/ui/panels/black_store_panel.py —— 黑市货架面板（UI-05F · 经济长尾）

数据由宿主从私服 127.0.0.1:7900 的 ``black_market_store`` 端点（或原版
Store / StoreBag 模型）注入：``set_goods([{id,itemId,name,price,priceUnit,
count,discount}])``、``set_currency(num)``。

「购买 / 刷新」按钮只发信号：``buy_requested(goods_id)`` /
``refresh_requested()``，由宿主走真实网关 ``buy_black_goods``（钱包实扣 +
响应 goodsList 经 ``GoodsHelper:fromNetworkGrantGoods`` 入包 + 同交易号幂等重放），
面板不重写业务逻辑；结果经 ``set_currency`` / ``set_result`` 回填。

图标走 ``AssetIcons``（读 pc_client/assets/index.json），缺资源纯文本降级；
不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class BlackStorePanel(QWidget):
    """黑市货架：商品列表 + 详情 + 元宝余额 + 购买/刷新入口。"""

    buy_requested = pyqtSignal(str)      # goods_id
    refresh_requested = pyqtSignal()     # 刷新货架（black_market_store）

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._goods = []
        self._selected = None
        self._currency = 0

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('黑市货架（0）', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.currency_lbl = QLabel('元宝：0', self)
        self.currency_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.currency_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.list = QListWidget(self)
        self.list.currentRowChanged.connect(self._on_current_changed)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        btns = QHBoxLayout()
        self.btn_refresh = QPushButton('刷新货架', self)
        self.btn_buy = QPushButton('购买', self)
        btns.addWidget(self.btn_refresh)
        btns.addWidget(self.btn_buy)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_refresh.clicked.connect(self._on_refresh)
        self.btn_buy.clicked.connect(self._on_buy)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def goods(self):
        return [dict(g) for g in self._goods]

    def selected_goods(self):
        return dict(self._selected) if self._selected else None

    def currency(self):
        return self._currency

    def currency_text(self):
        return self.currency_lbl.text()

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_goods(self, goods):
        self._goods = [dict(g) for g in (goods or [])]
        self._selected = None
        self.list.blockSignals(True)
        self.list.clear()
        for g in self._goods:
            self.list.addItem(self._row(g))
        self.list.setCurrentRow(-1)
        self.list.blockSignals(False)
        self.title_lbl.setText('黑市货架（%d）' % len(self._goods))
        self.detail.clear()

    def set_currency(self, num):
        try:
            self._currency = int(num)
        except (TypeError, ValueError):
            self._currency = 0
        self.currency_lbl.setText('元宝：%d' % self._currency)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        """宿主注入资源图标（INT-04）；None → 纯文本降级。"""
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ------------------------------------------------------------------ 选择
    @staticmethod
    def _row(g):
        unit = g.get('priceUnit') or '元宝'
        return '%s（%s）×%s  %s %s' % (
            g.get('name', g.get('id')), g.get('itemId', '?'),
            g.get('count', 1), g.get('price', '?'), unit)

    def select_goods(self, key):
        """按索引或商品 id 选中货架项；返回选中的 dict（未找到返回 None）。"""
        row = -1
        if isinstance(key, int):
            row = key
        else:
            for i, g in enumerate(self._goods):
                if str(g.get('id')) == str(key):
                    row = i
                    break
        if not (0 <= row < len(self._goods)):
            return None
        self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        self.list.blockSignals(False)
        self._show_detail(row)
        return self.selected_goods()

    def _on_current_changed(self, row):
        if 0 <= row < len(self._goods):
            self._show_detail(row)

    def _show_detail(self, row):
        g = self._goods[row]
        self._selected = g
        unit = g.get('priceUnit') or '元宝'
        self.detail.clear()
        self.detail.append_line('商品：%s' % g.get('name', g.get('id')),
                                color='#c9a86a', bold=True)
        self.detail.append_line('商品ID：%s' % g.get('id', '?'))
        self.detail.append_line('物品：%s' % g.get('itemId', '?'))
        self.detail.append_line('单价：%s %s' % (g.get('price', '?'), unit))
        self.detail.append_line('库存：%s' % g.get('count', '?'))
        if g.get('discount') not in (None, 0, '0'):
            self.detail.append_line('折扣：%s' % g.get('discount'))

    # ------------------------------------------------------------------ 动作
    def _on_refresh(self):
        self.refresh_requested.emit()

    def _on_buy(self):
        if self._selected is not None:
            self.buy_requested.emit(str(self._selected.get('id')))
