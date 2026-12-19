# -*- coding: utf-8 -*-
"""统一日切/周切口径（2026-11-25 接口审计 day-boundary-*）。

客户端约定：
  * 日切 = 05:00（`Helper:date("%Y%m%d", GetTime() - 5*3600)`）；
  * 论剑周数据在**周三**清（`clearFightRenQiInWednesday`）；
  * 其它周限（师门指点/领悟周限/商城周刷新）按周一 05:00 即可。

以前各模块混用 `int(time.time()) // 86400`（北京 08:00）、`// 604800`
（周四 08:00）、`%Y%W`（周一 00:00）和服务器本地时区，导致日限/周限错位。
本模块只做“本地时区 + 05:00 偏移”，所有模块统一从这里取。
"""
import time


def game_day(now=None):
    """游戏日：本地时区 05:00 分界，返回 `YYYYMMDD` 整数。"""
    t = int(now if now is not None else time.time()) - 5 * 3600
    return int(time.strftime('%Y%m%d', time.localtime(t)))


def game_week(now=None):
    """游戏周：本地时区周一 05:00 分界，返回 `YYYYWW` 整数。"""
    t = int(now if now is not None else time.time()) - 5 * 3600
    return int(time.strftime('%Y%W', time.localtime(t)))


def game_week_wednesday(now=None):
    """论剑周：本地时区周三 05:00 分界（客户端周三清周人气）。"""
    t = int(now if now is not None else time.time()) - 5 * 3600 - 2 * 86400
    return int(time.strftime('%Y%W', time.localtime(t)))
