# -*- coding: utf-8 -*-
"""pc_client/ui/panels/goods_info_panel.py —— 物品详情弹窗（UI-05F · 经济长尾）

数据由宿主从两处原版来源注入：

* ``set_goods({id,itemId,name,price,unit,dsc1,icon,itype})`` —— 私服
  ``get_goods/<goodsId>`` 应答或 ``GoodsHelper:getGoodsResClass(id)`` 的
  Goods 资源（``getName/getDsc/getIcon/getItemId``）；
* ``set_desc_info({name,desc,damage|protect,score,attrs:[{name,state,
  stateDesc,valueDesc}]})`` —— 原版 ``ItemDescInfo:getNormalWeaponDescInfo`` /
  ``getArmorDescInfo`` / ``getShenBingDescInfo`` 的结构化详情。

「查询详情 / 关闭」只发信号：``detail_requested(goods_id)`` /
``close_requested()``，由宿主调原版端点/模型取数据，面板只负责展示，不重写业务逻辑。

图标走 ``AssetIcons``，缺资源纯文本降级；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton,
                             QVBoxLayout, QWidget)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class GoodsInfoPanel(QWidget):
    """物品详情弹窗：图标 + 名称/价格 + 描述/属性 + 查询/关闭入口。"""

    detail_requested = pyqtSignal(str)   # goods_id（get_goods/<id>）
    close_requested = pyqtSignal()

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self._icons = AssetIcons()
        self._goods = {}
        self._desc_info = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)

        head = QHBoxLayout()
        self.icon_lbl = QLabel('', self)   # 资源图标（无 assets 时保持空=纯文本降级）
        self.icon_lbl.setFixedSize(64, 64)
        head.addWidget(self.icon_lbl)
        head_text = QVBoxLayout()
        self.name_lbl = QLabel('物品详情', self)
        self.name_lbl.setStyleSheet('color: #d4af6a; font-weight: bold;')
        head_text.addWidget(self.name_lbl)
        self.price_lbl = QLabel('', self)
        self.price_lbl.setStyleSheet('color: #e8e4d8;')
        head_text.addWidget(self.price_lbl)
        head.addLayout(head_text, 1)
        root.addLayout(head)

        self.detail = RichText(self)
        root.addWidget(self.detail, 2)

        self.attr_lbl = QLabel('属性（0）', self)
        self.attr_lbl.setStyleSheet('color: #9aa0ab;')
        root.addWidget(self.attr_lbl)
        self.attr_list = QListWidget(self)
        root.addWidget(self.attr_list, 1)

        btns = QHBoxLayout()
        self.btn_detail = QPushButton('查询详情', self)
        self.btn_close = QPushButton('关闭', self)
        btns.addWidget(self.btn_detail)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.result_lbl = QLabel('', self)
        self.result_lbl.setStyleSheet('color: #9aa0ab;')
        self.result_lbl.setWordWrap(True)
        root.addWidget(self.result_lbl)

        self.btn_detail.clicked.connect(self._on_detail)
        self.btn_close.clicked.connect(self._on_close)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    # ------------------------------------------------------------------ 查询
    def goods(self):
        return dict(self._goods)

    def desc_info(self):
        return dict(self._desc_info)

    def attr_count(self):
        return self.attr_list.count()

    def name_text(self):
        return self.name_lbl.text()

    def price_text(self):
        return self.price_lbl.text()

    def detail_text(self):
        return self.detail.plain()

    def result_text(self):
        return self.result_lbl.text()

    # ------------------------------------------------------------------ 注入
    def set_goods(self, goods):
        self._goods = dict(goods or {})
        name = self._goods.get('name') or self._goods.get('id') or '物品详情'
        self.name_lbl.setText(str(name))
        price = self._goods.get('price')
        if price is None:
            self.price_lbl.setText('')
        else:
            unit = self._goods.get('unit') or '元宝'
            self.price_lbl.setText('价格：%s %s' % (price, unit))
        self.detail.clear()
        dsc = self._goods.get('dsc1') or self._goods.get('dsc') or ''
        if dsc:
            self.detail.append_line('说明：%s' % dsc, color='#e8e4d8')
        self._desc_info = {}
        self.attr_list.clear()
        self.attr_lbl.setText('属性（0）')

    def set_desc_info(self, info):
        """注入原版 ItemDescInfo 结构化详情并渲染（描述 / 伤害或保护 / 评分 / 属性条）。"""
        self._desc_info = dict(info or {})
        self.attr_list.clear()
        self.detail.clear()
        dsc = (self._goods.get('dsc1') or self._goods.get('dsc') or '')
        if dsc:
            self.detail.append_line('说明：%s' % dsc, color='#e8e4d8')
        if self._desc_info.get('desc'):
            self.detail.append_line('描述：%s' % self._desc_info.get('desc'))
        if self._desc_info.get('damage') is not None:
            self.detail.append_line('伤害力+%s' % self._desc_info.get('damage'),
                                    color='#c9a86a', bold=True)
        if self._desc_info.get('protect') is not None:
            self.detail.append_line('保护力+%s' % self._desc_info.get('protect'),
                                    color='#c9a86a', bold=True)
        if self._desc_info.get('score') is not None:
            self.detail.append_line('武藏评分：%s' % self._desc_info.get('score'))
        attrs = self._desc_info.get('attrs') or []
        for a in attrs:
            if not isinstance(a, dict):
                continue
            line = '%s %s %s' % (a.get('name', ''), a.get('state', ''),
                                 a.get('valueDesc', ''))
            self.attr_list.addItem(line.strip())
            extra = a.get('stateDesc') or ''
            self.detail.append_line('%s %s%s' % (
                a.get('name', ''), a.get('state', ''),
                ('（%s）' % extra) if extra else ''), color='#e8e4d8')
        self.attr_lbl.setText('属性（%d）' % len(attrs))

    def set_result(self, text):
        self.result_lbl.setText(str(text or ''))

    def set_icon_pixmap(self, pixmap):
        if pixmap is not None:
            self.icon_lbl.setPixmap(pixmap)
        else:
            self.icon_lbl.clear()

    # ------------------------------------------------------------------ 动作
    def _on_detail(self):
        gid = self._goods.get('id')
        if gid is not None:
            self.detail_requested.emit(str(gid))

    def _on_close(self):
        self.close_requested.emit()
        self.hide()
