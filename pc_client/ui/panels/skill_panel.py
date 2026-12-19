# -*- coding: utf-8 -*-
"""pc_client/ui/panels/skill_panel.py —— 武学面板（UI-02）

数据由宿主从原版 Skill / Role 模型注入：``set_skills([{id,name,lv,exp,prepared}], prepares)``。
准备/升级经 ``prepare_requested(skill_id, type)`` / ``upgrade_requested(skill_id)``
回调宿主调原版模型，不重写业务逻辑。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.widgets.rich_text import RichText


class SkillPanel(QWidget):
    """武学列表 + 准备位 + 升级入口。"""
    prepare_requested = pyqtSignal(str, str)   # (skill_id, prepare_type)
    upgrade_requested = pyqtSignal(str)        # skill_id

    PREPARE_TYPES = ['quanjiao1', 'quanjiao2', 'neigong', 'qinggong', 'zhaojia', 'jianfa']

    def __init__(self, parent=None):
        super().__init__(parent)
        self._skills = []
        self._prepares = {}
        self._selected = None
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        self.list = QListWidget(self)
        root.addWidget(self.list, 2)
        self.list.itemClicked.connect(self._on_select)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.prepare_lbl = QLabel('准备位：', self)
        right.addWidget(self.prepare_lbl)
        row = QHBoxLayout()
        self.btn_prepare = QPushButton('准备', self)
        self.btn_upgrade = QPushButton('升级', self)
        row.addWidget(self.btn_prepare)
        row.addWidget(self.btn_upgrade)
        right.addLayout(row)
        root.addLayout(right, 1)

        self.btn_prepare.clicked.connect(self._on_prepare)
        self.btn_upgrade.clicked.connect(self._on_upgrade)

    # ---- 数据 ----
    def set_skills(self, skills, prepares=None):
        self._skills = list(skills or [])
        self._prepares = dict(prepares or {})
        self.list.clear()
        for s in self._skills:
            mark = '★' if s.get('prepared') else ' '
            self.list.addItem('%s %s  Lv%s  exp%s' % (
                mark, s.get('name', s.get('id')), s.get('lv', 0), s.get('exp', 0)))
        self.prepare_lbl.setText('准备位：' + ' · '.join(
            '%s=%s' % (k, v) for k, v in self._prepares.items()))

    def skills(self):
        return list(self._skills)

    def prepares(self):
        return dict(self._prepares)

    def _on_select(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self._skills):
            s = self._skills[row]
            self._selected = s
            self.detail.clear()
            self.detail.append_line('武学：%s' % s.get('name', s.get('id')),
                                    color='#c9a86a', bold=True)
            self.detail.append_line('ID：%s' % s.get('id'))
            self.detail.append_line('等级：%s' % s.get('lv', 0))
            self.detail.append_line('经验：%s' % s.get('exp', 0))

    def _on_prepare(self):
        if self._selected is not None:
            self.prepare_requested.emit(str(self._selected.get('id')), self.PREPARE_TYPES[0])

    def _on_upgrade(self):
        if self._selected is not None:
            self.upgrade_requested.emit(str(self._selected.get('id')))
