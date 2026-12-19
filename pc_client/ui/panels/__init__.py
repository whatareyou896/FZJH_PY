# -*- coding: utf-8 -*-
"""pc_client/ui/panels/__init__.py —— UI-02 核心界面组 A（6 面板）"""
from ui.panels.login_panel import LoginPanel            # noqa: F401
from ui.panels.hud_panel import MainHUDPanel            # noqa: F401
from ui.panels.attr_panel import AttrPanel              # noqa: F401
from ui.panels.bag_panel import BagPanel                # noqa: F401
from ui.panels.skill_panel import SkillPanel            # noqa: F401
from ui.panels.meridian_panel import MeridianPanel      # noqa: F401

PANEL_ORDER = ['login', 'hud', 'attr', 'bag', 'skill', 'meridian']
