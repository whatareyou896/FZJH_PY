# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/bind.py —— 数据绑定（字段 → 回调，set_attr 触发刷新）（UI-01）"""
from __future__ import annotations

from PyQt5.QtCore import QObject, pyqtSignal


class BindManager(QObject):
    """轻量绑定：bind(field, cb) 注册；set_field(field, value) 触发该字段全部回调。
    notify_all() 触发所有字段回调（demo 面板整版刷新用）。"""

    field_changed = pyqtSignal(str, object)  # (field, value)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fields = {}       # field -> last value
        self._bindings = {}     # field -> list[callable]

    def bind(self, field, callback):
        self._bindings.setdefault(field, []).append(callback)
        if field in self._fields:
            try:
                callback(self._fields[field])
            except Exception:
                import traceback
                traceback.print_exc()
        return lambda f=field, cb=callback: self._unbind(f, cb)

    def _unbind(self, field, callback):
        lst = self._bindings.get(field)
        if lst and callback in lst:
            lst.remove(callback)

    def set_field(self, field, value):
        self._fields[field] = value
        for cb in list(self._bindings.get(field, [])):
            try:
                cb(value)
            except Exception:
                import traceback
                traceback.print_exc()
        self.field_changed.emit(field, value)

    def get_field(self, field, default=None):
        return self._fields.get(field, default)

    def fields(self):
        return dict(self._fields)

    def notify_all(self):
        for field in list(self._fields.keys()):
            self.set_field(field, self._fields[field])
