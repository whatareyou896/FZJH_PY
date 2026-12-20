# -*- coding: utf-8 -*-
"""pc_client/ui/panels/homeland_panel.py —— 家园面板（UI-05B · 家园生活）

多 tab（地皮 / 家具 / 仆人 / 门客）展示原版家园数据，数据由宿主从
``HomelandAttr`` / ``DiQiModel`` / ``FurnitureModel`` / ``GuanJiaModel`` /
``MenKeModel`` 读取后注入（``set_attrs`` / ``set_lands`` / ``set_furnitures`` /
``set_servants`` / ``set_guests``），面板只展示、发信号，不重写业务逻辑：

  * 地皮：``land_claim_requested(dpId)`` → 宿主调原版 ``DiQiModel:getDiQi``
  * 家具：``furniture_requested(jjId)``  → 宿主调原版摆放入口
  * 仆人：``servant_requested(jobType)`` → 宿主调原版雇佣入口
  * 门客：``guest_requested(mobanId)``   → 宿主调原版招募入口

图标走 ``AssetIcons``（读 ``pc_client/assets/index.json``），缺资源纯文本降级。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QTabWidget, QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class HomelandPanel(QWidget):
    """家园：地皮 / 家具 / 仆人 / 门客 多 tab + 摘要 + 详情 + 动作入口。"""

    land_claim_requested = pyqtSignal(str)    # dpId
    furniture_requested = pyqtSignal(str)     # jjId
    servant_requested = pyqtSignal(str)       # jobType
    guest_requested = pyqtSignal(str)         # mobanId / name

    TAB_ORDER = ('land', 'furniture', 'servant', 'guest')
    TAB_LABELS = {'land': '地皮', 'furniture': '家具',
                  'servant': '仆人', 'guest': '门客'}
    ACTION_TEXT = {'land': '领取地契', 'furniture': '摆放家具',
                   'servant': '雇佣仆人', 'guest': '招募门客'}

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._data = {k: [] for k in self.TAB_ORDER}
        self._selected = {k: None for k in self.TAB_ORDER}
        self._attrs = {}

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        left = QVBoxLayout()
        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时空=纯文本降级）
        self.icon_lbl.setFixedSize(48, 48)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.title_lbl = QLabel('家园（地皮 / 家具 / 仆人 / 门客）', self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.title_lbl)
        self.summary_lbl = QLabel('家园状态：未读取', self)
        self.summary_lbl.setStyleSheet('color: #9aa0ab;')
        head_text.addWidget(self.summary_lbl)
        head.addLayout(head_text, 1)
        left.addLayout(head)

        self.tabs_widget = QTabWidget(self)
        self._lists = {}
        for key in self.TAB_ORDER:
            lst = QListWidget(self)
            lst.currentItemChanged.connect(
                lambda cur, prev, k=key: self._on_current_changed(k, cur))
            self._lists[key] = lst
            self.tabs_widget.addTab(lst, self.TAB_LABELS[key])
        self.tabs_widget.currentChanged.connect(self._on_tab_changed)
        left.addWidget(self.tabs_widget, 1)
        root.addLayout(left, 2)

        right = QVBoxLayout()
        self.detail = RichText(self)
        right.addWidget(self.detail, 1)
        self.btn_action = QPushButton(self.ACTION_TEXT['land'], self)
        right.addWidget(self.btn_action)
        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        right.addWidget(self.result_lbl)
        root.addLayout(right, 1)

        self.btn_action.clicked.connect(self._on_action)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def tabs(self):
        return list(self.TAB_ORDER)

    def current_tab(self):
        return self.TAB_ORDER[self.tabs_widget.currentIndex()]

    def set_tab(self, key):
        if key not in self.TAB_ORDER:
            return False
        self.tabs_widget.setCurrentIndex(self.TAB_ORDER.index(key))
        return True

    def list_for(self, key):
        return self._lists.get(key)

    def attrs(self):
        return dict(self._attrs)

    def lands(self):
        return list(self._data['land'])

    def furnitures(self):
        return list(self._data['furniture'])

    def servants(self):
        return list(self._data['servant'])

    def guests(self):
        return list(self._data['guest'])

    def selected(self, key):
        item = self._selected.get(key)
        return dict(item) if item else None

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_attrs(self, attrs):
        """HomelandAttr 摘要：fq_mid / fq_status / dq_count / dinner_rate。"""
        self._attrs = dict(attrs or {})
        fq_mid = self._attrs.get('fq_mid') or '-'
        status = self._attrs.get('fq_status')
        status_txt = {0: '未入住', 1: '已入住'}.get(status, str(status if status is not None else '-'))
        dq = self._attrs.get('dq_count', 0)
        dinner = self._attrs.get('dinner_rate')
        dinner_txt = '-' if dinner is None else str(dinner)
        self.summary_lbl.setText('家园状态：房屋 %s（%s） · 地契 %s · 食盒 %s' % (
            fq_mid, status_txt, dq, dinner_txt))

    def set_lands(self, lands):
        self._set_items('land', lands)

    def set_furnitures(self, items):
        self._set_items('furniture', items)

    def set_servants(self, items):
        self._set_items('servant', items)

    def set_guests(self, items):
        self._set_items('guest', items)

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        """宿主注入资源图标；None → 纯文本降级（清空图标位）。"""
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    def select_row(self, key, row):
        """选中某 tab 的第 row 行（同步详情与选中状态）。"""
        lst = self._lists.get(key)
        if lst is None or row < 0 or row >= lst.count():
            return None
        lst.setCurrentRow(row)
        return self.selected(key)

    # ------------------------------------------------------------------ 内部
    @staticmethod
    def _row(key, item):
        if key == 'land':
            return '%s  %s' % (item.get('dpId', item.get('id', '?')),
                               item.get('name', ''))
        if key == 'furniture':
            return '%s  %s  [%s]' % (item.get('jjId', item.get('id', '?')),
                                     item.get('name', ''),
                                     item.get('itypeCN', item.get('itype', '?')))
        if key == 'servant':
            return '%s  %s  %s' % (item.get('jobType', '?'),
                                   item.get('name', ''),
                                   item.get('sex', ''))
        return '%s  %s' % (item.get('mobanId', item.get('modal', '?')),
                           item.get('name', ''))

    def _set_items(self, key, items):
        self._data[key] = [dict(x) for x in (items or [])]
        self._selected[key] = None
        lst = self._lists[key]
        lst.blockSignals(True)
        lst.clear()
        for it in self._data[key]:
            lst.addItem(self._row(key, it))
        lst.blockSignals(False)
        idx = self.TAB_ORDER.index(key)
        self.tabs_widget.setTabText(idx, '%s(%d)' % (self.TAB_LABELS[key], len(self._data[key])))

    def _on_tab_changed(self, _idx):
        self.btn_action.setText(self.ACTION_TEXT[self.current_tab()])
        self.detail.clear()

    def _on_current_changed(self, key, cur):
        row = self._lists[key].row(cur) if cur is not None else -1
        if row < 0 or row >= len(self._data[key]):
            self._selected[key] = None
            return
        self._selected[key] = self._data[key][row]
        self.detail.clear()
        self.detail.append_line('%s：%s' % (self.TAB_LABELS[key], self._row(key, self._selected[key])),
                                color='#c9a86a', bold=True)
        for k, v in self._selected[key].items():
            if isinstance(v, (dict, list)):
                continue
            self.detail.append_line('%s：%s' % (k, v))

    def _on_action(self):
        key = self.current_tab()
        item = self._selected.get(key)
        if not item:
            self.set_result('请先选择一个%s' % self.TAB_LABELS[key])
            return
        if key == 'land':
            self.land_claim_requested.emit(str(item.get('dpId', item.get('id', ''))))
        elif key == 'furniture':
            self.furniture_requested.emit(str(item.get('jjId', item.get('id', ''))))
        elif key == 'servant':
            self.servant_requested.emit(str(item.get('jobType', item.get('id', ''))))
        else:
            self.guest_requested.emit(str(item.get('mobanId', item.get('modal',
                                                                     item.get('name', '')))))
