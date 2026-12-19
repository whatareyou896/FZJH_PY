# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/attr_bar.py —— 属性条（名称 + 进度 + cur/max 数值）（UI-01）"""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QWidget


class AttrBar(QWidget):
    """一行属性：名称 | 进度条 | "cur / max"。max<=0 时进度置 0。"""

    def __init__(self, name, cur=0, max_value=100, parent=None):
        super().__init__(parent)
        self._name = str(name)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._label = QLabel(self._name)
        self._label.setFixedWidth(64)
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(12)
        self._value = QLabel('')
        self._value.setFixedWidth(90)
        self._value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay.addWidget(self._label)
        lay.addWidget(self._bar, 1)
        lay.addWidget(self._value)
        self.set_value(cur, max_value)

    def set_name(self, name):
        self._name = str(name)
        self._label.setText(self._name)

    def set_value(self, cur, max_value):
        cur = float(cur or 0)
        max_value = float(max_value or 0)
        pct = 0 if max_value <= 0 else int(round(100.0 * min(cur / max_value, 1.0)))
        self._bar.setValue(pct)
        self._value.setText(self._fmt(cur, max_value))

    @staticmethod
    def _fmt(cur, max_value):
        def f(v):
            return ('%d' % v) if abs(v - round(v)) < 1e-9 else ('%.2f' % v)
        return '%s / %s' % (f(cur), f(max_value))

    def text(self):
        return self._value.text()
