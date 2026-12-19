# -*- coding: utf-8 -*-
"""pc_client/ui/panels/meridian_panel.py —— 经脉面板（UI-02）

数据由宿主从原版 Meridian / Role 模型注入：
  ``set_meridian({'meridianCount':.., 'acupointState':.., 'acupointCount':..,
                  'meridianLv':.., 'attrTotal':{...}})``
冲穴经 ``break_requested(meridian_index, acupoint_index)`` 回调宿主调原版
Meridian:acupointBreak（面板不重写随机事件/状态机）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QGridLayout, QGroupBox, QLabel, QPushButton,
                             QVBoxLayout, QWidget)

from ui.widgets.rich_text import RichText

STATE_NAMES = {1: '待冲穴', 2: '待固本', 3: '完成', 4: '暗疾', 5: '真气紊乱',
               6: '激活属性', 7: '培元'}


class MeridianPanel(QWidget):
    """经脉状态 + 属性加成 + 冲穴入口。"""
    break_requested = pyqtSignal(int, int)  # (meridian_index, acupoint_index)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        head = QGroupBox('经脉总览', self)
        hg = QGridLayout(head)
        self.labels = {}
        for i, (key, title) in enumerate([
            ('meridianCount', '已通经脉'), ('acupointCount', '已通穴道'),
            ('acupointState', '当前状态'), ('meridianLv', '经脉等级')]):
            hg.addWidget(QLabel(title, head), i, 0)
            lbl = QLabel('-', head)
            lbl.setObjectName('meridian_%s' % key)
            hg.addWidget(lbl, i, 1)
            self.labels[key] = lbl
        root.addWidget(head)

        self.brief = RichText(self)
        root.addWidget(self.brief, 1)

        btn = QPushButton('冲穴', self)
        btn.clicked.connect(self._on_break)
        root.addWidget(btn)

    def set_meridian(self, data):
        self._data = dict(data or {})
        for key, lbl in self.labels.items():
            v = self._data.get(key, '-')
            if key == 'acupointState':
                try:
                    v = STATE_NAMES.get(int(v), str(v))
                except (TypeError, ValueError):
                    pass
            lbl.setText(str(v))
        self.brief.clear()
        self.brief.append_line('经脉属性加成', color='#c9a86a', bold=True)
        for k, v in (self._data.get('attrTotal') or {}).items():
            self.brief.append_line('%-10s = %s' % (k, v))

    def data(self):
        return dict(self._data)

    def state_text(self):
        return self.labels['acupointState'].text()

    def _on_break(self):
        m = int(self._data.get('meridianCount', 0)) + 1
        a = int(self._data.get('acupointCount', 0)) + 1
        self.break_requested.emit(m, a)
