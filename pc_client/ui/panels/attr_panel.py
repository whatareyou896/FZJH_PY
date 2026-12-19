# -*- coding: utf-8 -*-
"""pc_client/ui/panels/attr_panel.py —— 角色属性面板（UI-02）

验收：面板显示的 final_attr 数值与 role_host.RoleHandle 输出一致。
数据由宿主从原版 RoleHandle 注入（``set_attrs(dict)``）；加点经回调
``attr_change_requested(name, value)`` 交宿主调原版 role:setAttr，不重写公式。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QGridLayout, QGroupBox, QLabel, QLineEdit,
                             QPushButton, QVBoxLayout, QWidget)

def _fmt(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-9:
        return '%d' % round(f)
    return '%.2f' % f


class AttrPanel(QWidget):
    """final_attr 全字段展示 + 后天属性加点（secStr/secDex/secCon/secInt）。"""
    attr_change_requested = pyqtSignal(str, int)

    FINAL_FIELDS = ['atk', 'def', 'dodge', 'parry', 'qiMax', 'neiliMax', 'jingMax',
                    'effectStr', 'effectDex', 'effectCon', 'effectInt', 'jiaLi',
                    'hit', 'protect', 'damage', 'lv', 'exp']
    POINT_FIELDS = ['secStr', 'secDex', 'secCon', 'secInt']

    def __init__(self, parent=None):
        super().__init__(parent)
        self._attrs = {}
        self._labels = {}
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        grid_box = QGroupBox('最终属性（原版 getFinalAttr）', self)
        grid = QGridLayout(grid_box)
        for i, f in enumerate(self.FINAL_FIELDS):
            name_lbl = QLabel(f)
            name_lbl.setStyleSheet('color: #9aa0ab;')
            val_lbl = QLabel('-')
            val_lbl.setObjectName('attr_%s' % f)
            grid.addWidget(name_lbl, i // 2, (i % 2) * 2)
            grid.addWidget(val_lbl, i // 2, (i % 2) * 2 + 1)
            self._labels[f] = val_lbl
        root.addWidget(grid_box, 1)

        pt_box = QGroupBox('后天属性加点', self)
        pt = QGridLayout(pt_box)
        self.edits = {}
        for i, f in enumerate(self.POINT_FIELDS):
            pt.addWidget(QLabel(f, pt_box), i, 0)
            e = QLineEdit('0', pt_box)
            btn = QPushButton('+', pt_box)
            btn.clicked.connect(lambda _=False, k=f: self._on_add(k))
            self.edits[f] = e
            pt.addWidget(e, i, 1)
            pt.addWidget(btn, i, 2)
        self.point_vals = QLabel('', pt_box)
        pt.addWidget(self.point_vals, len(self.POINT_FIELDS), 0, 1, 3)
        root.addWidget(pt_box)

    # ---- 数据 ----
    def set_attrs(self, attrs, points=None):
        """attrs: {field: final_attr 值}；points: {后天字段: 当前值}。"""
        self._attrs = dict(attrs or {})
        for f, lbl in self._labels.items():
            lbl.setText(_fmt(self._attrs.get(f, '-')))
        for f, e in self.edits.items():
            if points and f in points:
                e.setText(str(points[f]))
        if points:
            self.point_vals.setText(' · '.join('%s=%s' % (f, points[f]) for f in self.POINT_FIELDS))

    def attrs(self):
        return dict(self._attrs)

    def field_text(self, field):
        lbl = self._labels.get(field)
        return lbl.text() if lbl is not None else ''

    def _on_add(self, field):
        try:
            n = int(self.edits[field].text() or '0')
        except ValueError:
            n = 0
        if n > 0:
            self.attr_change_requested.emit(field, n)
