# -*- coding: utf-8 -*-
"""pc_client/ui/panels/hud_panel.py —— 主界面 HUD（UI-02）

显示货币/等级/气血内力、时间、入口按钮（切面板请求）。
所有数值由宿主从原版 RoleHandle 注入：``update(snapshot)``。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                             QPushButton, QVBoxLayout, QWidget)

from ui.widgets.attr_bar import AttrBar


class MainHUDPanel(QWidget):
    """主 HUD：货币/等级/状态条 + 入口按钮。"""
    navigate_requested = pyqtSignal(str)  # panel name

    ENTRIES = [('attr', '角色属性'), ('bag', '背包装备'), ('skill', '武学'), ('meridian', '经脉')]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._snapshot = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        head = QHBoxLayout()
        self.name_lbl = QLabel('未载入角色', self)
        self.name_lbl.setStyleSheet('font-size: 20px; color: #d4af6a; font-weight: bold;')
        self.meta_lbl = QLabel('', self)
        self.meta_lbl.setStyleSheet('color: #9aa0ab;')
        head.addWidget(self.name_lbl)
        head.addWidget(self.meta_lbl, 1)
        root.addLayout(head)

        bars = QGroupBox('状态', self)
        bv = QVBoxLayout(bars)
        self.bars = {}
        for key, title in [('qi', '气血'), ('neili', '内力'), ('jing', '精力')]:
            b = AttrBar(title)
            self.bars[key] = b
            bv.addWidget(b)
        root.addWidget(bars)

        self.currency = QLabel('银两 0 · 元宝 0', self)
        root.addWidget(self.currency)

        grid = QGridLayout()
        for i, (name, title) in enumerate(self.ENTRIES):
            btn = QPushButton(title, self)
            btn.clicked.connect(lambda _=False, n=name: self.navigate_requested.emit(n))
            grid.addWidget(btn, i // 2, i % 2)
        root.addLayout(grid, 1)

    def update(self, snapshot):
        """宿主注入的原版模型快照：name/lv/exp/money/yuanbao/qi/qiMax/neili/neiliMax/jing/jingMax。"""
        self._snapshot = dict(snapshot or {})
        s = self._snapshot
        self.name_lbl.setText(str(s.get('name', '未载入角色')))
        self.meta_lbl.setText('Lv %s · 经验 %s' % (s.get('lv', 1), s.get('exp', 0)))
        self.currency.setText('银两 %s · 元宝 %s' % (s.get('money', 0), s.get('yuanbao', 0)))
        for key, bar in self.bars.items():
            cur = s.get(key, 0)
            mx = s.get(key + 'Max', 0)
            try:
                bar.set_value(float(cur), float(mx))
            except (TypeError, ValueError):
                bar.set_value(0, 0)

    def snapshot(self):
        return dict(self._snapshot)
