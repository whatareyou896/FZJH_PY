# -*- coding: utf-8 -*-
"""pc_client/ui/main_window.py —— 主窗口：分组导航 + 面板栈 + 弹窗队列 + Toast（UI-01 / UI-06B）

- 左侧导航 QListWidget + 中央 QStackedWidget：
  · 旧 API（UI-01/02/03/04 冻结）：add_panel(name,title,widget) / show_panel / panel / panel_names
  · UI-06B 新增分组导航：add_group(title,[(name,title,widget),...]) 或 add_panel(...,group=)
    分组标题行不可点击（仅作视觉分组）；导航行与面板栈一一对应（分组标题不占栈位）。
- 内置 DialogQueue（一次一弹、防重入）与 Toast 便捷入口
- closeEvent → bridge.shutdown()（排空回调、停定时器）→ 干净退出

兼容性要点：不传 group 时行为与 UI-01 完全一致（导航行顺序 == 面板栈顺序，
nav.currentRowChanged → stack.setCurrentIndex(row)）；传 group 时分组标题行插在
对应面板段之前，导航 row 与栈 index 不再相等，改用 _row_to_idx 映射。
"""
from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QListWidget, QListWidgetItem,
                             QMainWindow, QMessageBox, QWidget)

from ui.widgets.dialog_queue import DialogQueue
from ui.widgets.toast import Toast


class MainWindow(QMainWindow):
    closed = pyqtSignal()

    def __init__(self, bridge, title='仿江湖 · PC 客户端', parent=None):
        super().__init__(parent)
        self.bridge = bridge
        self.setWindowTitle(title)
        self.resize(1100, 720)
        self._panels = {}       # name -> (index, widget)
        self._panel_rows = {}   # name -> nav row (仅面板行)
        self._row_to_idx = {}   # nav row -> stack index (仅面板行)
        self._groups = {}       # group title -> [name, ...] (保持插入顺序)
        self._group_order = []  # 分组标题出现顺序

        central = QWidget(self)
        lay = QHBoxLayout(central)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        self.nav = QListWidget(central)
        self.nav.setFixedWidth(160)
        self.stack = self._make_stack(central)
        lay.addWidget(self.nav)
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.nav.currentRowChanged.connect(self._on_nav_row)

        self.dialogs = DialogQueue(self)
        self.statusBar().showMessage('就绪')

    def _make_stack(self, parent):
        from PyQt5.QtWidgets import QStackedWidget
        return QStackedWidget(parent)

    def _on_nav_row(self, row):
        idx = self._row_to_idx.get(row)
        if idx is not None:
            self.stack.setCurrentIndex(idx)

    # ---- 面板管理（兼容旧 API + UI-06B 分组）----
    def add_panel(self, name, title, widget, group=None):
        """注册面板。group 非空时归入该分组（插入不可点击的分组标题行）。"""
        if name in self._panels:
            raise KeyError('panel exists: %s' % name)
        if group:
            if group not in self._groups:
                self._groups[group] = []
                self._group_order.append(group)
                hdr = QListWidgetItem('▍ %s' % group)
                hdr.setFlags(hdr.flags() & ~Qt.ItemIsSelectable & ~Qt.ItemIsEnabled)
                hdr.setForeground(Qt.darkGray)
                self.nav.addItem(hdr)
            self._groups[group].append(name)
        idx = self.stack.addWidget(widget)
        item = QListWidgetItem(('    %s' % title) if group else title)
        self.nav.addItem(item)
        row = self.nav.count() - 1
        self._panels[name] = (idx, widget)
        self._panel_rows[name] = row
        self._row_to_idx[row] = idx
        if self.stack.count() == 1:
            self.nav.setCurrentRow(row)
        return idx

    def add_group(self, title, panels):
        """批量注册一个分组：panels = [(name, title, widget), ...]。"""
        for name, label, widget in panels:
            self.add_panel(name, label, widget, group=title)
        return list(self._groups.get(title, []))

    def show_panel(self, name):
        if name not in self._panels:
            return False
        idx, _ = self._panels[name]
        row = self._panel_rows[name]
        self.nav.setCurrentRow(row)
        self.stack.setCurrentIndex(idx)
        self.statusBar().showMessage('切换到 %s' % name)
        return True

    def panel(self, name):
        ent = self._panels.get(name)
        return ent[1] if ent else None

    def panel_names(self):
        return list(self._panels.keys())

    # ---- UI-06B 分组查询 ----
    def groups(self):
        """分组标题列表（有序）。"""
        return list(self._group_order)

    def group_panels(self, title):
        """某分组下的面板 name 列表。"""
        return list(self._groups.get(title, []))

    # ---- 弹窗 / Toast 便捷入口 ----
    def confirm(self, title, text, on_result=None, auto=None):
        """二次确认（排队弹窗）。"""
        return self.dialogs.confirm(title, text, on_result=on_result, auto=auto)

    def alert(self, title, text, on_result=None, auto=None):
        return self.dialogs.enqueue(title, text, on_result=on_result, auto=auto)

    def toast(self, text, ms=1800):
        return Toast.show_toast(self, text, ms)

    # ---- 退出 ----
    def closeEvent(self, event):
        # 优雅退出：关桥（停定时器 + 排空跨线程回调 + 断信号），再收窗
        try:
            if self.bridge is not None:
                self.bridge.shutdown(timeout=2.0)
        except Exception:
            import traceback
            traceback.print_exc()
        event.accept()
        self.closed.emit()
        super().closeEvent(event)
