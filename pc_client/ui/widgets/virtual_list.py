# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/virtual_list.py —— 虚拟滚动列表（模型/视图，行惰性取值）（UI-01）

万级行数只创建可见行的 delegate；文本经 provider(row) 惰性求值，
``set_rows`` 是 O(1) 的模型重置（beginResetModel/endResetModel）。
"""
from PyQt5.QtCore import QAbstractListModel, QModelIndex, Qt
from PyQt5.QtWidgets import QListView


class VirtualListModel(QAbstractListModel):
    def __init__(self, rows=None, provider=None, parent=None):
        super().__init__(parent)
        self._rows = list(rows or [])
        self._provider = provider  # callable(row:int) -> str；None 则用 rows 原值

    # ---- QAbstractListModel ----
    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        row = index.row()
        if row < 0 or row >= len(self._rows):
            return None
        if role == Qt.DisplayRole:
            if self._provider is not None:
                try:
                    return str(self._provider(row))
                except Exception:
                    return '<ERR>'
            return str(self._rows[row])
        if role == Qt.UserRole:
            return self._rows[row]
        return None

    # ---- 数据操作 ----
    def set_rows(self, rows):
        self.beginResetModel()
        self._rows = list(rows)
        self.endResetModel()

    def set_provider(self, provider):
        self._provider = provider

    def row_at(self, row):
        if 0 <= row < len(self._rows):
            return self._rows[row]
        return None

    def count(self):
        return len(self._rows)


class VirtualList(QListView):
    """虚拟列表：set_rows(rows) 直传数据，或 set_provider(fn) 惰性取值。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._model = VirtualListModel()
        self.setModel(self._model)
        self.setUniformItemSizes(True)
        self.setAlternatingRowColors(True)
        self.setSpacing(1)
        self.setSelectionMode(QListView.SingleSelection)

    def set_rows(self, rows):
        self._model.set_rows(rows)

    def set_provider(self, provider, count):
        self._model.set_provider(provider)
        self._model.set_rows(range(count))

    def count(self):
        return self._model.count()

    def row_at(self, row):
        return self._model.row_at(row)
