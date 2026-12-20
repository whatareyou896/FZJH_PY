# -*- coding: utf-8 -*-
"""pc_client/ui/panels/asset_icon.py —— 资源图标加载器（UI-03）

优先从 INT-04 产物 ``pc_client/assets/index.json`` 读图标/地图缩略图，
按 key 取 QPixmap；无产物（未解包/被裁剪）时返回 None，面板走纯文本降级。
放在 panels/（UI-03 owned_paths）内，不改 widgets/core。

schema（fzjh-assets-v1）：
  assets/index.json            → {schema, categories:{icons/maps/...: 'x/index.json'}, summary}
  assets/<cat>/index.json      → {category, count, items:[{key,path,kind,size,bytes}]}
"""
from __future__ import annotations

import json
import os

from PyQt5.QtGui import QPixmap

# pc_client/ui/panels/asset_icon.py → pc_client/
_PC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(_PC, 'assets')


class AssetIcons:
    """按需加载 assets 图标/地图；无资源时全部返回 None（纯文本降级）。"""

    def __init__(self, assets_dir=None):
        self.assets_dir = assets_dir or ASSETS
        self._top = None
        self._idx = {}          # category -> {key: item dict}
        self._pix_cache = {}
        self._loaded = False

    def _ensure(self):
        if self._loaded:
            return
        self._loaded = True
        top_path = os.path.join(self.assets_dir, 'index.json')
        if not os.path.isfile(top_path):
            return
        try:
            with open(top_path, encoding='utf-8') as f:
                top = json.load(f)
        except (OSError, ValueError):
            return
        if top.get('schema') != 'fzjh-assets-v1':
            return
        self._top = top
        for cat, rel in (top.get('categories') or {}).items():
            p = os.path.join(self.assets_dir, rel)
            if not os.path.isfile(p):
                continue
            try:
                with open(p, encoding='utf-8') as f:
                    idx = json.load(f)
            except (OSError, ValueError):
                continue
            self._idx[cat] = {it['key']: it for it in idx.get('items', []) if 'key' in it}

    def available(self):
        self._ensure()
        return self._top is not None and bool(self._idx.get('icons'))

    def summary(self):
        self._ensure()
        return dict((self._top or {}).get('summary', {}))

    def keys(self, category):
        self._ensure()
        return list(self._idx.get(category, {}).keys())

    def pixmap(self, category, key=None):
        """取 QPixmap；key=None 时取该分类第一项；无资源/坏图返回 None。"""
        self._ensure()
        items = self._idx.get(category) or {}
        if not items:
            return None
        k = key if key in items else (next(iter(items)) if key is None else None)
        if k is None:
            return None
        ck = (category, k)
        if ck in self._pix_cache:
            return self._pix_cache[ck]
        item = items[k]
        path = os.path.join(self.assets_dir, item['path'])
        if not os.path.isfile(path):
            return None
        pm = QPixmap(path)
        if pm.isNull():
            return None
        self._pix_cache[ck] = pm
        return pm

    def icon(self, key=None):
        return self.pixmap('icons', key)

    def map_thumb(self, key=None):
        return self.pixmap('maps', key)

    def avatar(self, key=None):
        return self.pixmap('avatars', key)
