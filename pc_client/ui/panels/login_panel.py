# -*- coding: utf-8 -*-
"""pc_client/ui/panels/login_panel.py —— 登录/选档面板（UI-02）

数据来自原版 Lua 存档（ui_bridge 后由宿主注入 save 摘要）：
  - 存档列表：QListWidget 显示 code/name/lv/exp
  - 新建：输入姓名 → 回调宿主 create_role（原版 Role.new + 最小存档）
  - 进入：选中存档 → 回调宿主 load_role（不重写业务逻辑，宿主调原版模型）
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QPushButton, QVBoxLayout, QWidget)


class LoginPanel(QWidget):
    """登录/选档。宿主注入 ``set_saves([{code,name,lv,exp}, ...])``。"""
    enter_requested = pyqtSignal(str)   # code
    create_requested = pyqtSignal(str)  # name

    def __init__(self, parent=None):
        super().__init__(parent)
        self._saves = []
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        title = QLabel('我叫江湖 · 选择角色', self)
        title.setStyleSheet('font-size: 22px; color: #d4af6a; font-weight: bold;')
        root.addWidget(title)

        self.list = QListWidget(self)
        root.addWidget(self.list, 1)

        row = QHBoxLayout()
        self.name_edit = QLineEdit(self)
        self.name_edit.setPlaceholderText('新角色姓名')
        self.btn_new = QPushButton('新建角色', self)
        self.btn_enter = QPushButton('进入游戏', self)
        row.addWidget(self.name_edit, 1)
        row.addWidget(self.btn_new)
        row.addWidget(self.btn_enter)
        root.addLayout(row)

        self.status = QLabel('', self)
        self.status.setStyleSheet('color: #9aa0ab;')
        root.addWidget(self.status)

        self.btn_new.clicked.connect(self._on_new)
        self.btn_enter.clicked.connect(self._on_enter)
        self.list.itemDoubleClicked.connect(lambda _: self._on_enter())

    # ---- 数据 ----
    def set_saves(self, saves):
        self._saves = list(saves or [])
        self.list.clear()
        for s in self._saves:
            self.list.addItem('%s  |  %s  |  Lv %s  |  exp %s' % (
                s.get('code', '?'), s.get('name', '?'), s.get('lv', 1), s.get('exp', 0)))
        if self.list.count() > 0:
            self.list.setCurrentRow(0)

    def saves(self):
        return list(self._saves)

    def set_status(self, text):
        """宿主回填登录/连接状态（online/local/error 或可读提示）。"""
        self.status.setText(str(text or ''))

    def selected_code(self):
        row = self.list.currentRow()
        if 0 <= row < len(self._saves):
            return str(self._saves[row].get('code', ''))
        return ''

    # ---- 行为 ----
    def _on_new(self):
        name = self.name_edit.text().strip() or '测试侠客'
        self.status.setText('新建角色：' + name)
        self.create_requested.emit(name)

    def _on_enter(self):
        code = self.selected_code()
        if code:
            self.status.setText('进入：' + code)
            self.enter_requested.emit(code)
        else:
            self.status.setText('请先选择一个存档')
