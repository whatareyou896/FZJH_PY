# -*- coding: utf-8 -*-
"""官方副本目录（`ARCHIVE/game-data/sql/tbl_fuben_data.sql` + 当前 `map.lua`）。

服务端只用它做两件事：
  1. `get_config_fuben` 的开放状态：客户端 `map.lua` 里**没有**的旧副本
     （如 `fb311..fb318` 旧户型）返回 `status=0`，避免客户端 `Map:getMapById`
     拿到 nil 后进图崩溃；当前进包地图一律 `status=1`。
  2. 应答里带 `name / entryRoom1 / entryRoom2 / ouyuopen / 条件 / 奖励`，
     让私服的后台/调试端也能按官方数据核对；客户端只读 `status`，多余字段无副作用。

数据文件由 `scripts/fz_export_fuben_data.py` 生成；不要手改 JSON。
"""
import json
import os

_DATA = None


def _path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuben_data.json')


def load():
    global _DATA
    if _DATA is None:
        try:
            with open(_path(), encoding='utf-8') as f:
                _DATA = json.load(f)
        except Exception:                       # noqa: BLE001
            _DATA = {'count': 0, 'dungeons': {}}
    return _DATA


def _all():
    d = load().get('dungeons')
    return d if isinstance(d, dict) else {}


def get(fb_id):
    return _all().get(str(fb_id or '').strip())


def config(fb_id):
    """返回 `get_config_fuben` 用的目录项。

    未知 fbId：保持旧行为 `status=1`（自定义/测试地图仍可进），但标 `known=False`。
    已知但客户端没有的旧地图：`status=0`（不让她进，避免 nil 崩）。
    """
    fb = str(fb_id or '').strip()
    row = get(fb)
    if not row:
        return {'fbId': fb, 'known': False, 'status': 1}
    in_client = bool(row.get('in_client_map'))
    deleted = str(row.get('isdeleted') or 'N').upper() == 'Y'
    status = 1 if in_client and not deleted else 0
    return {
        'fbId': fb,
        'known': True,
        'status': status,
        'name': row.get('name') or '',
        'title': row.get('title') or '',
        'summary': row.get('summary') or '',
        'entryRoom1': row.get('entryRoom1') or '',
        'entryRoom2': row.get('entryRoom2') or '',
        'BGM': row.get('BGM') or '',
        'ouyuopen': row.get('ouyuopen') or 0,
        'state': row.get('state') or 0,
        'conditions': row.get('conditions') or [],
        'awards': row.get('awards') or [],
        'in_client_map': in_client,
        'in_official_sql': bool(row.get('in_official_sql')),
        'official_name': row.get('official_name') or '',
    }


def is_special(fb_id):
    fb = str(fb_id or '').strip()
    return fb.startswith(('fb20', 'fb30', 'fb40')) and fb not in ('fb20', 'fb30', 'fb40')


def special_ids():
    return [fb for fb in sorted(_all()) if is_special(fb)]
