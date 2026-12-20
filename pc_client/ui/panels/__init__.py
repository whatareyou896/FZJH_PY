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

# ---- UI-05A..H 长尾面板（UI-05Z 聚合导出）----
from ui.panels.shenbing_panel import ShenBingPanel            # noqa: F401
from ui.panels.self_created_panel import SelfCreatedPanel      # noqa: F401
from ui.panels.fistfoot_panel import FistFootPanel             # noqa: F401
from ui.panels.practice_panel import PracticePanel             # noqa: F401
from ui.panels.homeland_panel import HomelandPanel             # noqa: F401
from ui.panels.house_skin_panel import HouseSkinPanel          # noqa: F401
from ui.panels.homeland_life_panel import HomelandLifePanel    # noqa: F401
from ui.panels.biwu_panel import BiwuPanel                     # noqa: F401
from ui.panels.lunjian_panel import LunjianPanel               # noqa: F401
from ui.panels.pvp_match_panel import PvpMatchPanel            # noqa: F401
from ui.panels.challenge_map_panel import ChallengeMapPanel    # noqa: F401
from ui.panels.dream_panel import DreamPanel                   # noqa: F401
from ui.panels.inherit_panel import InheritPanel               # noqa: F401
from ui.panels.teacher_build_panel import TeacherBuildPanel    # noqa: F401
from ui.panels.exam_panel import ExamPanel                     # noqa: F401
from ui.panels.tujian_panel import TuJianPanel                 # noqa: F401
from ui.panels.chessboard_panel import ChessboardPanel         # noqa: F401
from ui.panels.gambling_panel import GamblingPanel             # noqa: F401
from ui.panels.minigame_panel import MiniGamePanel             # noqa: F401
from ui.panels.black_store_panel import BlackStorePanel        # noqa: F401
from ui.panels.pay_panel import PayPanel                       # noqa: F401
from ui.panels.exchange_panel import ExchangePanel             # noqa: F401
from ui.panels.goods_info_panel import GoodsInfoPanel          # noqa: F401
from ui.panels.ranking_panel import RankingPanel               # noqa: F401
from ui.panels.community_panel import CommunityPanel           # noqa: F401
from ui.panels.guide_panel import GuidePanel                   # noqa: F401
from ui.panels.title_skin_panel import TitleSkinPanel          # noqa: F401
from ui.panels.misc_dialogs import (BindingMailDialog, BindingShiMingInfoDialog,
                                     ArchiveDialog, UpdateDialog, AgreementDialog,
                                     RetrieveArchiveDialog, SetNameDialog,
                                     SwitchServerDialog, DIALOG_CLASSES)  # noqa: F401

PANEL_ORDER = ['login', 'hud', 'attr', 'bag', 'skill', 'meridian']
PANEL_ORDER_B = ['task', 'map', 'store', 'activity', 'settings', 'mail', 'dialog']

# UI-05 分组面板常量（UI-05Z 聚合导出）
PANEL_ORDER_A = ['shenbing', 'self_created', 'fistfoot', 'practice']
PANEL_ORDER_C = ['biwu', 'lunjian', 'pvp_match']
PANEL_ORDER_D = ['challenge_map', 'dream', 'inherit', 'teacher_build', 'exam']
PANEL_ORDER_E = ['tujian', 'chessboard', 'gambling', 'minigame']
PANEL_ORDER_F = ['black_store', 'pay', 'exchange', 'goods_info']
PANEL_ORDER_G = ['ranking', 'community', 'guide', 'title_skin']
PANEL_ORDER_H = [d.SCREEN_ID for d in DIALOG_CLASSES]

# 全部 UI-05 面板类（供 --panels all / 聚合报告消费）
PANELS_UI05 = {
    'A': [ShenBingPanel, SelfCreatedPanel, FistFootPanel, PracticePanel],
    'B': [HomelandPanel, HouseSkinPanel, HomelandLifePanel],
    'C': [BiwuPanel, LunjianPanel, PvpMatchPanel],
    'D': [ChallengeMapPanel, DreamPanel, InheritPanel, TeacherBuildPanel, ExamPanel],
    'E': [TuJianPanel, ChessboardPanel, GamblingPanel, MiniGamePanel],
    'F': [BlackStorePanel, PayPanel, ExchangePanel, GoodsInfoPanel],
    'G': [RankingPanel, CommunityPanel, GuidePanel, TitleSkinPanel],
    'H': list(DIALOG_CLASSES),
}
