# -*- coding: utf-8 -*-
"""pc_client/ui/panels/pay_panel.py —— 充值 / 钱包面板（UI-05F · 经济长尾）

数据由宿主从私服 127.0.0.1:7900 的 ``get_yuanbao``（钱包元宝）与
``get_applestore_list``（官方充值商品表）端点注入：
``set_wallet({yuanbao, ...})``、``set_products([{id,name,dsc,yuanbao,
real_price,key}])``。

「充值 / 刷新」只发信号：``recharge_requested(key)`` / ``refresh_requested()``，
由宿主调原版 ``check_pay_sign``（服务端短路发放元宝）并重查 ``get_yuanbao``
写回 ``User:setRoleAttr('yuanbao', ...)``，面板不重写业务逻辑；结果经
``set_wallet`` / ``set_result`` 回填。

图标走 ``AssetIcons``，缺资源纯文本降级；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class PayPanel(QWidget):
    """充值商店：钱包余额 + 充值档位 + 详情 + 充值/刷新入口。"""

    recharge_requested = pyqtSignal(str)   # 商品 key（com.mkjump...）
    refresh_requested = pyqtSignal()       # 刷新钱包/商品表

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._wallet = {}
        self._products = []
        self._selected = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('充值 / 钱包', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.wallet_lbl = QLabel('元宝：0', self)
        self.wallet_lbl.setStyleSheet('color: #e8e4d8;')
        head_text.addWidget(self.wallet_lbl)
        self.wallet_extra_lbl = QLabel('', self)
        self.wallet_extra_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.wallet_extra_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.product_lbl = QLabel('充值档位（0）', self)
        self.product_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.product_lbl)
        self.list = QListWidget(self)
        self.list.currentRowChanged.connect(self._on_current_changed)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        btns = QHBoxLayout()
        self.btn_refresh = QPushButton('刷新', self)
        self.btn_recharge = QPushButton('充值', self)
        btns.addWidget(self.btn_refresh)
        btns.addWidget(self.btn_recharge)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_refresh.clicked.connect(self._on_refresh)
        self.btn_recharge.clicked.connect(self._on_recharge)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def wallet(self):
        return dict(self._wallet)

    def wallet_text(self):
        return self.wallet_lbl.text()

    def products(self):
        return [dict(p) for p in self._products]

    def selected_product(self):
        return dict(self._selected) if self._selected else None

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_wallet(self, wallet):
        self._wallet = dict(wallet or {})
        yb = self._wallet.get('yuanbao', 0)
        try:
            yb = int(yb)
        except (TypeError, ValueError):
            yb = 0
        self.wallet_lbl.setText('元宝：%d' % yb)
        extra = []
        for k in sorted(self._wallet):
            if k == 'yuanbao':
                continue
            extra.append('%s=%s' % (k, self._wallet.get(k)))
        self.wallet_extra_lbl.setText(' '.join(extra))

    def set_products(self, products):
        self._products = [dict(p) for p in (products or [])]
        self._selected = None
        self.list.blockSignals(True)
        self.list.clear()
        for p in self._products:
            self.list.addItem(self._row(p))
        self.list.setCurrentRow(-1)
        self.list.blockSignals(False)
        self.product_lbl.setText('充值档位（%d）' % len(self._products))
        self.detail.clear()

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ------------------------------------------------------------------ 选择
    @staticmethod
    def _row(p):
        return '%s  元宝+%s  ¥%s' % (
            p.get('name', p.get('id', '?')), p.get('yuanbao', '?'),
            p.get('real_price', '?'))

    def select_product(self, key):
        """按索引、key 或商品 id 选中档位；返回选中的 dict。"""
        row = -1
        if isinstance(key, int):
            row = key
        else:
            for i, p in enumerate(self._products):
                if str(p.get('key')) == str(key) or str(p.get('id')) == str(key):
                    row = i
                    break
        if not (0 <= row < len(self._products)):
            return None
        self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        self.list.blockSignals(False)
        self._show_detail(row)
        return self.selected_product()

    def _on_current_changed(self, row):
        if 0 <= row < len(self._products):
            self._show_detail(row)

    def _show_detail(self, row):
        p = self._products[row]
        self._selected = p
        self.detail.clear()
        self.detail.append_line('充值档位：%s' % p.get('name', p.get('id')),
                                color='#c9a86a', bold=True)
        self.detail.append_line('ID：%s' % p.get('id', '?'))
        self.detail.append_line('商品键：%s' % p.get('key', '?'))
        self.detail.append_line('元宝：+%s' % p.get('yuanbao', '?'))
        self.detail.append_line('售价：%s' % p.get('real_price', '?'))
        if p.get('dsc'):
            self.detail.append_line('说明：%s' % p.get('dsc'))

    # ------------------------------------------------------------------ 动作
    def _on_refresh(self):
        self.refresh_requested.emit()

    def _on_recharge(self):
        if self._selected is not None:
            self.recharge_requested.emit(str(self._selected.get('key') or
                                             self._selected.get('id')))
