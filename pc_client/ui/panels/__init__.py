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

# ===========================================================================
# UI-06B · 全量 51 面板分组清单 + 统一工厂
#   spec = (name, title, cls, kind)
#   kind: core=无参 / dialog_core=parent_window / fight=无参 /
#         demo=handle(role_handle) / role=role_handle / misc=role_handle(QDialog)
#   组成：核心A 6 + 核心B 7 + 战斗演出 3 + 长尾 A–H 35 = 51
# ===========================================================================
from ui.fight_panel import FightPanel               # noqa: E402
from ui.fight_view import FightView                 # noqa: E402
from ui.demo_panel import DemoPanel                 # noqa: E402

_SPEC_GROUPS = [
    ('核心·登录与角色', [
        ('login', '登录', LoginPanel, 'core'),
        ('hud', '主界面', MainHUDPanel, 'core'),
        ('attr', '属性', AttrPanel, 'core'),
        ('bag', '背包', BagPanel, 'core'),
        ('skill', '武学', SkillPanel, 'core'),
        ('meridian', '经脉', MeridianPanel, 'core'),
    ]),
    ('核心·玩法', [
        ('task', '任务', TaskPanel, 'core'),
        ('map', '地图挂机', MapPanel, 'core'),
        ('store', '商店', StorePanel, 'core'),
        ('activity', '活动', ActivityPanel, 'core'),
        ('settings', '设置存档', SettingsPanel, 'core'),
        ('mail', '邮件', MailPanel, 'core'),
        ('dialog', '弹窗', CommonDialogPanel, 'dialog_core'),
    ]),
    ('战斗演出', [
        ('fight', '战斗', FightPanel, 'fight'),
        ('fight_view', '战斗视图', FightView, 'fight'),
        ('demo', '角色演示', DemoPanel, 'demo'),
    ]),
    ('长尾A·武学养成', [
        ('shenbing', '神兵', ShenBingPanel, 'role'),
        ('self_created', '自创武学', SelfCreatedPanel, 'role'),
        ('fistfoot', '拳脚天赋', FistFootPanel, 'role'),
        ('practice', '练功', PracticePanel, 'role'),
    ]),
    ('长尾B·家园生活', [
        ('homeland', '家园', HomelandPanel, 'role'),
        ('house_skin', '装修', HouseSkinPanel, 'role'),
        ('homeland_life', '家园生活', HomelandLifePanel, 'role'),
    ]),
    ('长尾C·比武PVP', [
        ('biwu', '比武', BiwuPanel, 'role'),
        ('lunjian', '论剑', LunjianPanel, 'role'),
        ('pvp_match', 'PVP匹配', PvpMatchPanel, 'role'),
    ]),
    ('长尾D·挑战梦境', [
        ('challenge_map', '挑战图', ChallengeMapPanel, 'role'),
        ('dream', '梦境', DreamPanel, 'role'),
        ('inherit', '传承', InheritPanel, 'role'),
        ('teacher_build', '师门建设', TeacherBuildPanel, 'role'),
        ('exam', '科举', ExamPanel, 'role'),
    ]),
    ('长尾E·图鉴棋牌', [
        ('tujian', '图鉴', TuJianPanel, 'role'),
        ('chessboard', '棋盘', ChessboardPanel, 'role'),
        ('gambling', '赌坊', GamblingPanel, 'role'),
        ('minigame', '小游戏', MiniGamePanel, 'role'),
    ]),
    ('长尾F·经济长尾', [
        ('black_store', '黑市', BlackStorePanel, 'role'),
        ('pay', '充值', PayPanel, 'role'),
        ('exchange', '兑换', ExchangePanel, 'role'),
        ('goods_info', '物品详情', GoodsInfoPanel, 'role'),
    ]),
    ('长尾G·社交系统', [
        ('ranking', '排行', RankingPanel, 'role'),
        ('community', '社区', CommunityPanel, 'role'),
        ('guide', '引导', GuidePanel, 'role'),
        ('title_skin', '称号外观', TitleSkinPanel, 'role'),
    ]),
    ('长尾H·次要弹窗', [
        (d.SCREEN_ID, d.TITLE or d.SCREEN_ID, d, 'misc') for d in DIALOG_CLASSES
    ]),
]

PANEL_GROUPS = {group: list(specs) for group, specs in _SPEC_GROUPS}
ALL_PANELS = [spec for _group, specs in _SPEC_GROUPS for spec in specs]
ALL_PANEL_NAMES = [spec[0] for spec in ALL_PANELS]


def build_panel(spec, host=None, win=None):
    """按 spec 构造面板实例；host 提供 role_handle，win 提供 parent。"""
    name, _title, cls, kind = spec
    rh = getattr(host, 'role_handle', None) if host is not None else None
    if kind == 'dialog_core':
        return cls(win)
    if kind == 'demo':
        return cls(rh)
    if kind in ('role', 'misc'):
        return cls(role_handle=rh)
    # core / fight：无参（面板由 add_panel 置 parent）
    return cls()


def build_all_panels(host=None, win=None):
    """返回 [(name, title, widget), ...]（51 个，按分组顺序）。"""
    return [(name, title, build_panel(spec, host=host, win=win))
            for spec in ALL_PANELS
            for name, title in [(spec[0], spec[1])]]
