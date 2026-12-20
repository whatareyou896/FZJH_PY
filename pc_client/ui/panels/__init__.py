# -*- coding: utf-8 -*-
"""pc_client/ui/panels/__init__.py —— 核心面板组 A（UI-02）+ 组 B（UI-03）"""
from ui.panels.login_panel import LoginPanel            # noqa: F401
from ui.panels.hud_panel import MainHUDPanel            # noqa: F401
from ui.panels.attr_panel import AttrPanel              # noqa: F401
from ui.panels.bag_panel import BagPanel                # noqa: F401
from ui.panels.skill_panel import SkillPanel            # noqa: F401
from ui.panels.meridian_panel import MeridianPanel      # noqa: F401
from ui.panels.task_panel import TaskPanel              # noqa: F401
from ui.panels.map_panel import MapPanel                # noqa: F401
from ui.panels.store_panel import StorePanel            # noqa: F401
from ui.panels.activity_panel import ActivityPanel      # noqa: F401
from ui.panels.settings_panel import SettingsPanel      # noqa: F401
from ui.panels.mail_panel import MailPanel              # noqa: F401
from ui.panels.common_dialog import CommonDialogPanel   # noqa: F401
from ui.panels.asset_icon import AssetIcons             # noqa: F401

PANEL_ORDER = ['login', 'hud', 'attr', 'bag', 'skill', 'meridian']
PANEL_ORDER_B = ['task', 'map', 'store', 'activity', 'settings', 'mail', 'dialog']
