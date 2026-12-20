# -*- coding: utf-8 -*-
"""pc_client/ui/panels/mail_panel.py —— 邮件面板（UI-03）

数据由宿主从原版邮件模型注入：``set_mails([{id,title,from,read,hasReward}])``。
读取/领取经 ``read_requested(mail_id)`` / ``claim_requested(mail_id)`` 回调宿主
调原版邮件入口，不重写业务逻辑；结果经 ``set_result(text)`` 回填。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ui.widgets.rich_text import RichText
from ui.widgets.virtual_list import VirtualList


class MailPanel(QWidget):
    """邮件列表 + 详情 + 读取/领取按钮。"""
    read_requested = pyqtSignal(str)    # mail_id
    claim_requested = pyqtSignal(str)   # mail_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mails = []
        self._selected = None
        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        left = QVBoxLayout()
        self.title_lbl = QLabel('邮件（0）')
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        left.addWidget(self.title_lbl)
        self.list = VirtualList(self)
        self.list.clicked.connect(self._on_select)
        left.addWidget(self.list, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        row = QHBoxLayout()
        self.btn_read = QPushButton('读取', self)
        self.btn_claim = QPushButton('领取附件', self)
        row.addWidget(self.btn_read)
        row.addWidget(self.btn_claim)
        right.addLayout(row)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_read.clicked.connect(self._on_read)
        self.btn_claim.clicked.connect(self._on_claim)

    def set_mails(self, mails):
        self._mails = list(mails or [])
        self._selected = None
        self.list.set_rows([self._row(m) for m in self._mails])
        self.title_lbl.setText('邮件（%d）' % len(self._mails))
        self.detail.clear()
        self.result_lbl.setText('')

    def mails(self):
        return list(self._mails)

    def selected_mail(self):
        return self._selected

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    @staticmethod
    def _row(m):
        mark = '★' if m.get('hasReward') else ' '
        flag = '已读' if m.get('read') else '未读'
        return '%s[%s] %s — %s' % (mark, flag, m.get('title', m.get('id')), m.get('from', '系统'))

    def _on_select(self, index):
        row = index.row()
        if 0 <= row < len(self._mails):
            m = self._mails[row]
            self._selected = m
            self.detail.clear()
            self.detail.append_line('标题：%s' % m.get('title', m.get('id')),
                                    color='#c9a86a', bold=True)
            self.detail.append_line('发件：%s' % m.get('from', '系统'))
            self.detail.append_line('附件：%s' % ('有' if m.get('hasReward') else '无'))
            self.detail.append_line('正文：%s' % m.get('body', ''))

    def _on_read(self):
        if self._selected is not None:
            self.read_requested.emit(str(self._selected.get('id')))

    def _on_claim(self):
        if self._selected is not None:
            self.claim_requested.emit(str(self._selected.get('id')))
