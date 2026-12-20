# -*- coding: utf-8 -*-
"""pc_client/ui/panels/gambling_panel.py —— 赌坊面板（UI-05E）

数据由宿主从原版 ``GamblingHouseLayer`` 押注语义 / 角色货币注入：
``set_state(state)``（diceState/wager/wagerType/money）+ ``set_wager_types(types)``。
押注/派奖经 ``bet_requested(wager_type, amount)`` / ``settle_requested()``
回调宿主调原版角色货币模型（addAttr money），本面板只展示与发信号。

原版 ``GamblingHouseLayer`` 依赖未解密的 Layer/GamblingHouseUI 资源，
无头下按「合法空态 + 货币真实读写」降级（见探针 [辅助] 标注）。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class GamblingPanel(QWidget):
    """赌坊押注类型 + 骰子状态 + 货币 + 押注/结算入口。"""

    bet_requested = pyqtSignal(str, int)   # (wager_type, amount)
    settle_requested = pyqtSignal()

    WAGER_TYPES = ('large', 'small', 'oddnumber', 'evennumber')

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._state = {}
        self._types = list(self.WAGER_TYPES)
        self._selected_type = None
        self._icons = AssetIcons()

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        root.addWidget(self.icon_lbl)
        self.title_lbl = QLabel('赌坊 · 押注', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 16px;')
        root.addWidget(self.title_lbl)
        self.detail = RichText(self)
        root.addWidget(self.detail, 1)
        self.money_lbl = QLabel('银两：0', self)
        root.addWidget(self.money_lbl)
        bet_row = QHBoxLayout()
        for t in self._types:
            b = QPushButton(t, self)
            b.clicked.connect(lambda _=False, x=t: self._select_type(x))
            bet_row.addWidget(b)
        root.addLayout(bet_row)
        btns = QHBoxLayout()
        self.btn_bet = QPushButton('押注 100', self)
        self.btn_settle = QPushButton('结算', self)
        btns.addWidget(self.btn_bet)
        btns.addWidget(self.btn_settle)
        root.addLayout(btns)
        self.result_lbl = QLabel('', self)
        root.addWidget(self.result_lbl)

        self.btn_bet.clicked.connect(self._on_bet)
        self.btn_settle.clicked.connect(self.settle_requested.emit)

    # ---- 数据注入 ----
    def set_wager_types(self, types):
        self._types = list(types or self.WAGER_TYPES)

    def wager_types(self):
        return list(self._types)

    def set_state(self, state):
        """state: {dice_state, wager, wager_type, money, dice:[d1,d2,d3]}。"""
        self._state = dict(state or {})
        self.detail.clear()
        for k in ('dice_state', 'wager', 'wager_type', 'dice'):
            if k in self._state:
                self.detail.append_line('%s：%s' % (k, self._state[k]))
        self.money_lbl.setText('银两：%s' % self._state.get('money', 0))
        if self._state:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def state(self):
        return dict(self._state)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _select_type(self, t):
        self._selected_type = t
        self.result_lbl.setText('押注类型：%s' % t)

    def selected_type(self):
        return self._selected_type

    def _on_bet(self):
        self.bet_requested.emit(self._selected_type or self._types[0], 100)
