# -*- coding: utf-8 -*-
"""pc_client/ui/demo_panel.py —— 角色属性 demo 面板（读 role_host.RoleHandle）（UI-01）

- 头部：姓名 / 等级 / 经验 / 银两 / 元宝
- 属性条（cur/max）：气 / 内力 / 精
- 派生属性：atk / def / dodge / parry / effectStr / effectDex / jiaLi
- set_attr(name, value)：调原版 role:setAttr → 一次绑定字段刷新（验收项）
"""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QFrame, QGridLayout, QGroupBox, QHBoxLayout,
                             QLabel, QTabWidget, QVBoxLayout, QWidget)

from ui.widgets.attr_bar import AttrBar
from ui.widgets.bind import BindManager


def _fmt(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-9:
        return '%d' % round(f)
    return '%.2f' % f


class DemoPanel(QWidget):
    """角色面板：构造后 refresh() 一次；set_attr() 改字段并自动刷新绑定字段。"""

    HEADER_FIELDS = ['name', 'lv', 'exp', 'money', 'yuanbao']
    BAR_PAIRS = [('qi', 'qiMax', '气'), ('neili', 'neiliMax', '内力'), ('jing', 'jingMax', '精')]
    FINAL_FIELDS = ['atk', 'def', 'dodge', 'parry', 'effectStr', 'effectDex', 'jiaLi']

    def __init__(self, handle, parent=None):
        super().__init__(parent)
        self.handle = handle
        self.bind = BindManager(self)
        self._labels = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        # ---- 头部 ----
        head = QFrame(self)
        head.setObjectName('Panel')
        hlay = QHBoxLayout(head)
        self._name_label = QLabel('', head)
        self._name_label.setStyleSheet('font-size: 20px; color: #d4af6a; font-weight: bold;')
        hlay.addWidget(self._name_label)
        self._meta_label = QLabel('', head)
        self._meta_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        hlay.addWidget(self._meta_label, 1)
        root.addWidget(head)

        # ---- Tab：属性 / 摘要 ----
        tabs = QTabWidget(self)
        root.addWidget(tabs, 1)

        attr_tab = QWidget(tabs)
        av = QVBoxLayout(attr_tab)
        bars = QGroupBox('状态', attr_tab)
        bv = QGridLayout(bars)
        bv.setSpacing(6)
        for i, (cur_f, max_f, title) in enumerate(self.BAR_PAIRS):
            bar = AttrBar(title)
            bv.addWidget(bar, i, 0)
            self.bind.bind(cur_f, lambda v, b=bar, c=cur_f: self._refresh_bar(b, c))
        av.addWidget(bars)

        finals = QGroupBox('战斗属性', attr_tab)
        fv = QGridLayout(finals)
        fv.setSpacing(6)
        for i, f in enumerate(self.FINAL_FIELDS):
            name_lbl = QLabel(f)
            name_lbl.setStyleSheet('color: #9aa0ab;')
            val_lbl = QLabel('-')
            val_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            fv.addWidget(name_lbl, i // 2, (i % 2) * 2)
            fv.addWidget(val_lbl, i // 2, (i % 2) * 2 + 1)
            self._labels[f] = val_lbl
            self.bind.bind(f, lambda v, l=val_lbl: l.setText(_fmt(v)))
        av.addWidget(finals)
        av.addStretch(1)
        tabs.addTab(attr_tab, '属性')

        rich_tab = QWidget(tabs)
        rv = QHBoxLayout(rich_tab)
        from ui.widgets.rich_text import RichText
        self.brief = RichText(rich_tab)
        rv.addWidget(self.brief)
        tabs.addTab(rich_tab, '摘要')

        # 头部绑定
        self.bind.bind('name', lambda v: self._name_label.setText(str(v)))
        self.bind.bind('lv', lambda v: self._refresh_meta())
        self.bind.bind('exp', lambda v: self._refresh_meta())
        self.bind.bind('money', lambda v: self._refresh_meta())
        self.bind.bind('yuanbao', lambda v: self._refresh_meta())

        self.refresh()

    # ---- 取值（带容错：缺属性不崩） ----
    def _read(self, field):
        h = self.handle
        try:
            if field in ('name', 'lv', 'exp', 'money', 'yuanbao'):
                if field == 'name':
                    return h.attr('name')
                if field == 'lv':
                    return h.get_lv()
                if field == 'exp':
                    return h.get_exp()
                return h.attr(field)
            return h.final_attr(field)
        except Exception as e:
            return 'ERR: %s' % str(e)[:60]

    def _refresh_bar(self, bar, cur_field):
        try:
            cur = self.handle.attr(cur_field)
            max_v = self.handle.final_attr(cur_field + 'Max' if not cur_field.endswith('Max') else cur_field)
        except Exception:
            return
        bar.set_value(cur, max_v)

    def _refresh_meta(self):
        try:
            self._meta_label.setText(
                'Lv %s · 经验 %s · 银两 %s · 元宝 %s' % (
                    self.bind.get_field('lv', '-'),
                    self.bind.get_field('exp', '-'),
                    self.bind.get_field('money', '-'),
                    self.bind.get_field('yuanbao', '-')))
        except Exception:
            pass

    # ---- 对外 ----
    def refresh(self):
        """从 RoleHandle 重读全部绑定字段（触发对应回调刷新 UI）。"""
        for f in self.HEADER_FIELDS:
            self.bind.set_field(f, self._read(f))
        for cur_f, max_f, _t in self.BAR_PAIRS:
            self.bind.set_field(cur_f, self._read(cur_f))
        for f in self.FINAL_FIELDS:
            self.bind.set_field(f, self._read(f))
        self.brief.clear()
        self.brief.append_line('角色摘要（getFinalAttr 链）', color='#c9a86a', bold=True)
        for f in self.FINAL_FIELDS:
            self.brief.append_line('%-10s = %s' % (f, _fmt(self.bind.get_field(f))),
                                   color='#9aa0ab')

    def set_attr(self, name, value):
        """验收项：一次 set_attr → 绑定字段刷新。"""
        ret = self.handle.set_attr(name, value)
        self.refresh()
        return ret

    def bound_text(self, field):
        lbl = self._labels.get(field)
        return lbl.text() if lbl is not None else ''
