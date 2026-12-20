# -*- coding: utf-8 -*-
"""pc_client/ui/panels/house_skin_panel.py —— 装修 / 皮肤面板（UI-05B · 家园生活）

数据由宿主从原版 ``ChangeHouseSkin`` / ``HouseSkin`` 模型注入：
``set_skins([{skinId,name,rarity,price,purchased,operation}])``、
``set_current(skin_id, name)``、``set_currency(name, num)``。

「使用」/「购买」按钮只发信号：``use_requested(skinId)`` /
``buy_requested(skinId)``，由宿主调原版 ``ChangeHouseSkin:useUI`` /
``ChangeHouseSkin:buyUI``（内部 ``HouseSkin:setSkinId`` 写回当前皮肤），
面板不重写业务逻辑；结果经 ``set_result`` 回填。

图标走 ``AssetIcons``（读 ``pc_client/assets/index.json``），缺资源纯文本降级。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class HouseSkinPanel(QWidget):
    """皮肤列表（已购/在售）+ 当前皮肤/货币 + 使用/购买入口。"""

    use_requested = pyqtSignal(str)    # skin_id
    buy_requested = pyqtSignal(str)    # skin_id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._skins = []
        self._selected = None
        self._current_id = None
        self._currency_name = '苍黄令'
        self._currency_num = 0
        self._layer_config = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('装修 / 皮肤（ChangeHouseSkin）', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.current_lbl = QLabel('当前皮肤：-', self)
        self.current_lbl.setStyleSheet('color: #e8e4d8;')
        head_text.addWidget(self.current_lbl)
        self.currency_lbl = QLabel('苍黄令：0', self)
        self.currency_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.currency_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.list = QListWidget(self)
        self.list.currentItemChanged.connect(self._on_current_changed)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        btns = QHBoxLayout()
        self.btn_use = QPushButton('使用', self)
        self.btn_buy = QPushButton('购买', self)
        btns.addWidget(self.btn_use)
        btns.addWidget(self.btn_buy)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_use.clicked.connect(self._on_use)
        self.btn_buy.clicked.connect(self._on_buy)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def skins(self):
        return [dict(s) for s in self._skins]

    def selected_skin(self):
        return dict(self._selected) if self._selected else None

    def current_skin(self):
        return self._current_id

    def currency_text(self):
        return self.currency_lbl.text()

    def layer_config(self):
        return dict(self._layer_config) if isinstance(self._layer_config, dict) else self._layer_config

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_skins(self, skins):
        self._skins = [dict(s) for s in (skins or [])]
        self._selected = None
        self.list.blockSignals(True)
        self.list.clear()
        for s in self._skins:
            self.list.addItem(self._row(s))
        self.list.blockSignals(False)
        self.title_lbl.setText('装修 / 皮肤（%d 套）' % len(self._skins))

    def set_current(self, skin_id, name=None):
        self._current_id = skin_id
        if name is None:
            name = ''
            for s in self._skins:
                if s.get('skinId') == skin_id:
                    name = s.get('name', '')
                    break
        self.current_lbl.setText('当前皮肤：%s%s' % (
            skin_id if skin_id else '-', ('（%s）' % name) if name else ''))

    def set_currency(self, name, num):
        self._currency_name = name or self._currency_name
        self._currency_num = num
        self.currency_lbl.setText('%s：%s' % (self._currency_name, self._currency_num))

    def set_layer_config(self, cfg):
        """宿主注入 HouseSkin:getBackgroundLayerConfig('MainLayer') 摘要。"""
        self._layer_config = cfg

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def select_skin(self, skin_id):
        for i, s in enumerate(self._skins):
            if s.get('skinId') == skin_id:
                self.list.setCurrentRow(i)
                return self.selected_skin()
        return None

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _row(s):
        tag = '已拥有' if s.get('purchased') else '未拥有'
        return '%s  %s  [%s]  价格 %s%s' % (
            s.get('skinId', '?'), s.get('name', ''), tag, s.get('price', 0),
            ('  ' + s.get('currency', '')) if s.get('currency') else '')

    def _on_current_changed(self, cur, _prev=None):
        row = self.list.row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._skins):
            self._selected = None
            return
        s = self._skins[row]
        self._selected = s
        self.detail.clear()
        self.detail.append_line('皮肤：%s' % s.get('name', s.get('skinId', '?')),
                                color='#c9a86a', bold=True)
        self.detail.append_line('ID：%s' % s.get('skinId', '?'))
        self.detail.append_line('品质：%s' % s.get('rarity', '?'))
        self.detail.append_line('价格：%s' % s.get('price', 0))
        self.detail.append_line('状态：%s' % ('已拥有' if s.get('purchased') else '未拥有'))
        self.detail.append_line('操作：%s' % s.get('operation', '使用' if s.get('purchased') else '购买'))
        if self._layer_config is not None:
            self.detail.append_line('背景层配置：%s' % self._layer_config)

    def _on_use(self):
        if self._selected:
            self.use_requested.emit(str(self._selected.get('skinId', '')))

    def _on_buy(self):
        if self._selected:
            self.buy_requested.emit(str(self._selected.get('skinId', '')))
