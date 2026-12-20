# -*- coding: utf-8 -*-
"""pc_client/ui/panels/practice_panel.py —— 练功/打坐/领悟入口面板（UI-05A · 武学养成）

三条入口对应原版模型（均由 MOD-03 验证 headless 可 require）：
  * 在线练功 ``LianGongSystem``（create(role) → setSelectLv/isLianGonging）
  * 打坐修炼 ``XiuLianSystem``（create(role) → setSelectLv/isXiuLianing）
  * 招式练习/领悟 ``ActiveSkillPracticeModel``（ActiveZhaoPractice 入口）+ 境界/残页配置表

数据由宿主注入：``set_modes(modes)``（可用入口列表）+ ``set_practice(dict)``（状态）。
按钮经 ``start_practice_requested(mode)`` / ``stop_practice_requested(mode)``
回调宿主调原版模型，面板只展示与发信号。

图标走 ``AssetIcons``（读 assets/index.json，缺资源纯文本降级）。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class PracticePanel(QWidget):
    """练功/打坐/领悟三入口 + 状态展示。"""

    start_practice_requested = pyqtSignal(str)   # mode: liangong/xiuLian/zhaoPractice
    stop_practice_requested = pyqtSignal(str)

    MODES = (
        ('liangong', '在线练功'),
        ('xiuLian', '打坐修炼'),
        ('zhaoPractice', '招式练习/领悟'),
    )

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._modes = []
        self._state = {}
        self._selected_mode = None
        self._icons = AssetIcons()

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        self.list = QListWidget(self)
        self.list.itemClicked.connect(self._on_select)
        root.addWidget(self.list, 2)

        right = QVBoxLayout()
        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(72)
        right.addWidget(self.icon_lbl)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.state_lbl = QLabel('状态：空闲', self)
        right.addWidget(self.state_lbl)
        btns = QHBoxLayout()
        self.btn_start = QPushButton('开始', self)
        self.btn_stop = QPushButton('结束', self)
        btns.addWidget(self.btn_start)
        btns.addWidget(self.btn_stop)
        right.addLayout(btns)
        self.result_lbl = QLabel('', self)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_start.clicked.connect(self._on_start)
        self.btn_stop.clicked.connect(self._on_stop)

    # ---- 数据注入 ----
    def set_modes(self, modes=None):
        """modes: [(key,label), ...]；缺省用内置三入口。"""
        self._modes = list(modes or self.MODES)
        self.list.clear()
        for key, label in self._modes:
            self.list.addItem('%s  (%s)' % (label, key))
        if self._modes:
            pm = self._icons.icon()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def modes(self):
        return list(self._modes)

    def set_practice(self, state):
        """state: {mode, select_lv, practicing, realm_count, canye_count, ...}。"""
        self._state = dict(state or {})
        self.detail.clear()
        for k in ('mode', 'select_lv', 'practicing', 'duration',
                  'realm_count', 'canye_count', 'skill_id'):
            if k in self._state:
                self.detail.append_line('%s：%s' % (k, self._state[k]))
        self.state_lbl.setText('状态：%s' % (
            '修行中' if self._state.get('practicing') else '空闲'))
        if self._state:
            pm = self._icons.map_thumb()
            if pm is not None:
                self.icon_lbl.setPixmap(pm)

    def practice_state(self):
        return dict(self._state)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ---- 交互 ----
    def _on_select(self, item):
        row = self.list.row(item)
        if 0 <= row < len(self._modes):
            self._selected_mode = self._modes[row][0]

    def selected_mode(self):
        return self._selected_mode

    def _on_start(self):
        mode = self._selected_mode or (self._modes[0][0] if self._modes else None)
        if mode:
            self.start_practice_requested.emit(mode)

    def _on_stop(self):
        mode = self._selected_mode or (self._modes[0][0] if self._modes else None)
        if mode:
            self.stop_practice_requested.emit(mode)
