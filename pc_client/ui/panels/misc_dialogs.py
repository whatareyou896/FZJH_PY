# -*- coding: utf-8 -*-
"""pc_client/ui/panels/misc_dialogs.py —— 次要弹窗/零星屏扫尾（UI-05H）

按原版 res/Layer 清单逐屏补 8 个次要弹窗（自绘 QDialog，不用 QMessageBox——
offscreen 段错误见 dialog_queue.py 注释）。每屏自包含、构造 `(role_handle=None,parent=None)`，
提供 `create(parent=None)` 工厂 + 真实控件字段名（取自原版 UI）+ 按钮信号。

8 屏：BindingMail / BindingShiMingInfo / Archive / Update / Agreement /
RetrieveArchive / SetName / SwitchServer。
图标走 AssetIcons（读 assets/index.json，缺资源纯文本降级）；不做动效。
"""
from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout)

from ui.panels.asset_icon import AssetIcons
from ui.widgets.rich_text import RichText


class _BaseDialog(QDialog):
    """次要弹窗基类：标题 + 说明 + 原版控件字段展示 + 确认/取消按钮。"""

    action_requested = pyqtSignal(str)     # key

    SCREEN_ID = 'base'
    TITLE = ''
    FIELDS = ()                            # 原版 UI 控件字段名（来自 res/Layer）
    TEXT = ''

    def __init__(self, role_handle=None, parent=None):
        super().__init__(parent)
        self.role_handle = role_handle
        self.setWindowTitle(self.TITLE or self.SCREEN_ID)
        self.setModal(True)
        self._answer = None
        self._icons = AssetIcons()
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(10)

        self.icon_lbl = QLabel('', self)
        self.icon_lbl.setFixedHeight(48)
        root.addWidget(self.icon_lbl)
        self.title_lbl = QLabel(self.TITLE or self.SCREEN_ID, self)
        self.title_lbl.setStyleSheet('color: #d4af6a; font-weight: bold; font-size: 14px;')
        root.addWidget(self.title_lbl)
        self.detail = RichText(self)
        root.addWidget(self.detail, 1)
        self._render_fields()

        btns = QHBoxLayout()
        self.btn_ok = QPushButton('确定', self)
        self.btn_cancel = QPushButton('取消', self)
        self.btn_ok.clicked.connect(lambda: self._act('ok'))
        self.btn_cancel.clicked.connect(lambda: self._act('cancel'))
        btns.addWidget(self.btn_ok)
        btns.addWidget(self.btn_cancel)
        root.addLayout(btns)
        pm = self._icons.icon()
        if pm is not None:
            self.icon_lbl.setPixmap(pm)

    def _render_fields(self):
        self.detail.clear()
        if self.TEXT:
            self.detail.append_line(self.TEXT)
        for f in self.FIELDS:
            self.detail.append_line('%s：%s' % (f, self._field_value(f)))

    def _field_value(self, field):
        """默认从角色属性取同名字段；无则合法空串。"""
        if self.role_handle is not None:
            try:
                getter = getattr(self.role_handle, 'attr', None)
                if getter is not None:
                    v = getter(field)
                    if v is not None:
                        return v
            except Exception:  # noqa: BLE001
                pass
        return ''

    def _act(self, key):
        self._answer = key
        self.action_requested.emit(key)

    # ---- 公共 API（探针断言点）----
    @property
    def screen_id(self):
        return self.SCREEN_ID

    def fields(self):
        return list(self.FIELDS)

    def answer(self):
        return self._answer

    def detail_text(self):
        return self.detail.plain()

    @classmethod
    def create(cls, parent=None, role_handle=None):
        return cls(role_handle=role_handle, parent=parent)


class BindingMailDialog(_BaseDialog):
    SCREEN_ID = 'binding_mail'
    TITLE = '绑定邮箱'
    FIELDS = ('Text_BindName', 'Text_SendName', 'Text_desc', 'Text_desc2')
    TEXT = '绑定邮箱以接收账号与安全通知。'


class BindingShiMingInfoDialog(_BaseDialog):
    SCREEN_ID = 'binding_shiming'
    TITLE = '实名信息'
    FIELDS = ('Text_BindName', 'Text_SendName', 'Text_desc', 'Text_desc3')
    TEXT = '实名认证信息（合法空态）。'


class ArchiveDialog(_BaseDialog):
    SCREEN_ID = 'archive'
    TITLE = '存档信息'
    FIELDS = ('Text_capture', 'Text_exp', 'Text_idDesc', 'Text_emailDesc', 'Text_info')
    TEXT = '角色存档概览。'

    def _field_value(self, field):
        if self.role_handle is not None:
            try:
                if field == 'Text_exp':
                    return self.role_handle.get_exp()
                if field == 'Text_info':
                    getter = getattr(self.role_handle, 'attr', None)
                    return getter('name') if getter else ''
            except Exception:  # noqa: BLE001
                pass
        return ''


class UpdateDialog(_BaseDialog):
    SCREEN_ID = 'update'
    TITLE = '版本更新'
    FIELDS = ('Text_name',)
    TEXT = '检查客户端版本更新。'


class AgreementDialog(_BaseDialog):
    SCREEN_ID = 'agreement'
    TITLE = '用户协议'
    FIELDS = ('agreement_text',)
    TEXT = '用户协议与隐私政策（合法空态）。'


class RetrieveArchiveDialog(_BaseDialog):
    SCREEN_ID = 'retrieve_archive'
    TITLE = '找回存档'
    FIELDS = ('Text_12', 'Text_BindName', 'Text_SendName', 'Text_desc')
    TEXT = '通过绑定邮箱找回存档。'


class SetNameDialog(_BaseDialog):
    SCREEN_ID = 'set_name'
    TITLE = '设置名称'
    FIELDS = ('Text_2', 'Text_3', 'Text_notice')
    TEXT = '设置角色/存档名称。'


class SwitchServerDialog(_BaseDialog):
    SCREEN_ID = 'switch_server'
    TITLE = '切换服务器'
    FIELDS = ('server_list', 'current_server')
    TEXT = '切换游戏服务器（合法空态）。'


# 逐屏清单（探针据此遍历，保证覆盖 ≥8 屏）
DIALOG_CLASSES = (
    BindingMailDialog,
    BindingShiMingInfoDialog,
    ArchiveDialog,
    UpdateDialog,
    AgreementDialog,
    RetrieveArchiveDialog,
    SetNameDialog,
    SwitchServerDialog,
)
