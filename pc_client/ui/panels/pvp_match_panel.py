# -*- coding: utf-8 -*-
"""pc_client/ui/panels/pvp_match_panel.py —— PVP 匹配 / 战报面板（UI-05C · 比武 PVP）

数据由宿主从 pvp1 模型（``PVPRoom`` 招式流 / ``PVPClient`` 字段）与
``ReplayPVPBattleRunner`` / ``pvp_roleData_verify`` 校验链路注入：
``set_status(text)``、``set_matches([{rid, name, players, state}])``、
``set_reports([{id, title, result, time}])``。

按钮只发信号：``verify_requested()``（参战数据校验 pvp_roleData_verify）、
``match_requested(rid/name)``（匹配）、``replay_requested(report_id)``
（回放战报 ReplayPVPBattleRunner），由宿主调原版模型/端点，面板不重写业务
逻辑。图标走 ``AssetIcons``，缺资源纯文本降级；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class PvpMatchPanel(QWidget):
    """PVP 匹配：在线状态 / 校验 / 匹配列表 + 战报列表 / 回放。"""

    verify_requested = pyqtSignal()           # pvp_roleData_verify
    match_requested = pyqtSignal(str)         # rid / name
    replay_requested = pyqtSignal(str)        # report id

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._self_status = '离线'
        self._matches = []
        self._reports = []
        self._selected_match = None
        self._selected_report = None

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('PVP 匹配 / 战报', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.status_lbl = QLabel('状态：离线', self)
        self.status_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.status_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.match_lbl = QLabel('匹配列表（0）', self)
        self.match_lbl.setStyleSheet('color: #9aa0ab;')
        left.addWidget(self.match_lbl)
        self.match_list = QListWidget(self)
        self.match_list.currentItemChanged.connect(self._on_match_changed)
        left.addWidget(self.match_list, 1)
        btns = QHBoxLayout()
        self.btn_verify = QPushButton('校验参战数据', self)
        self.btn_match = QPushButton('开始匹配', self)
        btns.addWidget(self.btn_verify)
        btns.addWidget(self.btn_match)
        left.addLayout(btns)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.report_lbl = QLabel('战报（0）', self)
        self.report_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.report_lbl)
        self.report_list = QListWidget(self)
        self.report_list.currentItemChanged.connect(self._on_report_changed)
        right.addWidget(self.report_list, 1)
        self.btn_replay = QPushButton('回放战报', self)
        right.addWidget(self.btn_replay)
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_verify.clicked.connect(self._on_verify)
        self.btn_match.clicked.connect(self._on_match)
        self.btn_replay.clicked.connect(self._on_replay)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def status_text(self):
        return self._self_status

    def matches(self):
        return [dict(m) for m in self._matches]

    def reports(self):
        return [dict(r) for r in self._reports]

    def selected_match(self):
        return dict(self._selected_match) if self._selected_match else None

    def selected_report(self):
        return dict(self._selected_report) if self._selected_report else None

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_status(self, text):
        self._self_status = str(text or '离线')
        self.status_lbl.setText('状态：%s' % self._self_status)

    def set_matches(self, items):
        self._matches = [dict(m) for m in (items or [])]
        self._selected_match = None
        self.match_list.blockSignals(True)
        self.match_list.clear()
        for m in self._matches:
            self.match_list.addItem('%s  %s  玩家 %s  %s' % (
                m.get('rid', '?'), m.get('name', ''),
                m.get('players', '-'), m.get('state', '')))
        self.match_list.blockSignals(False)
        self.match_lbl.setText('匹配列表（%d）' % len(self._matches))

    def set_reports(self, items):
        self._reports = [dict(r) for r in (items or [])]
        self._selected_report = None
        self.report_list.blockSignals(True)
        self.report_list.clear()
        for r in self._reports:
            self.report_list.addItem('%s  %s  %s' % (
                r.get('id', '?'), r.get('title', ''), r.get('result', '')))
        self.report_list.blockSignals(False)
        self.report_lbl.setText('战报（%d）' % len(self._reports))

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def select_match(self, row):
        if row < 0 or row >= self.match_list.count():
            return None
        self.match_list.setCurrentRow(row)
        return self.selected_match()

    def select_report(self, row):
        if row < 0 or row >= self.report_list.count():
            return None
        self.report_list.setCurrentRow(row)
        return self.selected_report()

    # ------------------------------------------------------------------ 内部
    def _on_match_changed(self, cur, _prev=None):
        row = self.match_list.row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._matches):
            self._selected_match = None
            return
        m = self._matches[row]
        self._selected_match = m
        self.detail.clear()
        self.detail.append_line('匹配：%s %s' % (m.get('rid', '?'), m.get('name', '')),
                                color='#c9a86a', bold=True)
        for k, v in m.items():
            if isinstance(v, (dict, list)):
                continue
            self.detail.append_line('%s：%s' % (k, v))

    def _on_report_changed(self, cur, _prev=None):
        row = self.report_list.row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._reports):
            self._selected_report = None
            return
        r = self._reports[row]
        self._selected_report = r
        self.detail.clear()
        self.detail.append_line('战报 #%s：%s' % (r.get('id', '?'), r.get('title', '')),
                                color='#c9a86a', bold=True)
        for k, v in r.items():
            if isinstance(v, (dict, list)):
                continue
            self.detail.append_line('%s：%s' % (k, v))

    def _on_verify(self):
        self.verify_requested.emit()

    def _on_match(self):
        m = self._selected_match or (self._matches[0] if self._matches else None)
        self.match_requested.emit(str((m or {}).get('rid') or (m or {}).get('name') or 'pvp1'))

    def _on_replay(self):
        r = self._selected_report or (self._reports[0] if self._reports else None)
        self.replay_requested.emit(str((r or {}).get('id') or '0'))
