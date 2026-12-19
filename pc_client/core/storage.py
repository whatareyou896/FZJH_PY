# -*- coding: utf-8 -*-
"""pc_client/core/storage.py —— 真实存档存储层（owner: core，CORE-01）

目标：让**原版** `app.DataBase` / `app.extends.tableToString` / `app.extends.md5` 原样运行，
只把最底层的 4 个平台能力换成 PC 实现：

  | 原版调用                                   | PC 实现（本文件）                                  | 落盘位置                              |
  |-------------------------------------------|---------------------------------------------------|---------------------------------------|
  | `cc.UserDefault:getInstance():getStringForKey` | `Storage.ud_get`                                 | `pc_client/saves/userdefault.json`    |
  | `cc.FileUtils:getInstance():*`             | `Storage.file_*` / `mkdir` / `read_file` / ...     | `pc_client/saves/luaTablePath/<md5>`  |
  | `JMForLua:encrypt/decrypt`                 | `Storage.jm_encrypt/jm_decrypt`（复用 `jhserver/fz_crypto.py` JHHU02 hex 容器） | — |
  | `md5` / `luaTableEncode/Decode`            | 原版纯 Lua `app.extends.md5` / `tableToString`     | —（在 `shims/40_storage.lua` 里 require）|

对外 API：
  st = Storage(saves_dir=None)                 # 默认 pc_client/saves/
  st.attach(L)                                 # 给 lua 运行时注入 _PC.storage 并重载 40_storage.lua
  L, st = open_runtime(assets=None, saves_dir=None)
  st.export_zip(path) -> (zip_path, files)     # PC 备份包（manifest + RoleData.lua + userdefault.json）
  st.import_zip(path) -> dict                  # 支持 PC 备份包 / 官服账号 v2 包 / 裸 RoleData 包
  lua_to_py(tbl)                               # Lua table -> Python dict/list

自检：`D:/software/python/python pc_client/probes/storage/run.py`
"""
from __future__ import annotations

import binascii
import hashlib
import json
import os
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(CLIENT_DIR)
SHIMS_DIR = os.path.join(CLIENT_DIR, 'shims')
DEFAULT_SAVES = os.path.join(CLIENT_DIR, 'saves')

# jhserver/fz_crypto.py（只读复用，不修改）
_JH = os.path.join(ROOT, 'jhserver')
if _JH not in sys.path:
    sys.path.insert(0, _JH)
try:
    import fz_crypto  # type: ignore
except Exception as _e:  # pragma: no cover - 仅在 jhserver 缺失时
    fz_crypto = None
    _FZ_ERR = str(_e)

if HERE not in sys.path:
    sys.path.insert(0, HERE)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)
# 注意：core.loader 需在 sys.path 含 CLIENT_DIR 时导入（probe 里已插）
from core.loader import create_runtime  # noqa: E402

SAVE_ZIP_FORMAT = 'fzjh_pc_save'
SAVE_ZIP_VERSION = 1
ROLE_KEY = 'RoleData'


def _posix(p):
    return str(p).replace('\\', '/')


def _md5(s: str) -> str:
    return hashlib.md5(s.encode('utf-8')).hexdigest()


def lua_to_py(v, depth=0):
    """lupa Lua table -> Python dict/list（纯数组表转 list，其余转 dict；数字保持原样）。"""
    if depth > 64:
        return '<max-depth>'
    if hasattr(v, 'items') and hasattr(v, 'keys') and not isinstance(v, (dict, list, tuple, str, bytes)):
        # lupa _LuaTable
        keys = list(v.keys())
        if keys and all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [lua_to_py(v[k], depth + 1) for k in range(1, len(keys) + 1)]
        return {k: lua_to_py(val, depth + 1) for k, val in v.items()}
    if isinstance(v, dict):
        return {k: lua_to_py(val, depth + 1) for k, val in v.items()}
    if isinstance(v, (list, tuple)):
        return [lua_to_py(val, depth + 1) for val in v]
    return v


def py_to_lua(L, v):
    """Python dict/list -> Lua table（递归）；给写回 Lua 用。"""
    if isinstance(v, dict):
        t = L.table()
        for k, val in v.items():
            t[k] = py_to_lua(L, val)
        return t
    if isinstance(v, (list, tuple)):
        t = L.table()
        for i, val in enumerate(v, 1):
            t[i] = py_to_lua(L, val)
        return t
    return v


def norm_json(v):
    """把数值统一成可比较的规范形式（int 与 float 等值视为相等）。"""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        f = float(v)
        return int(f) if f == int(f) else round(f, 10)
    if isinstance(v, dict):
        return {str(k): norm_json(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [norm_json(x) for x in v]
    return v


class Storage:
    """PC 侧存储后端：saves/<userdefault.json, luaTablePath/<md5>>。"""

    MAGIC = b'JHHU02'  # 存档容器魔数（与 fz_crypto.KNOWN 对齐）

    def __init__(self, saves_dir=None):
        self.dir = os.path.abspath(saves_dir or DEFAULT_SAVES)
        self.lua_dir = os.path.join(self.dir, 'luaTablePath')
        self.ud_path = os.path.join(self.dir, 'userdefault.json')
        self.log_path = os.path.join(self.dir, 'storage.log')
        self._ud = None
        self.logs = []
        os.makedirs(self.lua_dir, exist_ok=True)
        if fz_crypto is None:
            self.log('[warn] fz_crypto 不可用，JMForLua 退化为明文: %s' % _FZ_ERR)

    # ------------------------------------------------------------------ log
    def log(self, msg: str):
        line = '%s %s' % (time.strftime('%H:%M:%S'), msg)
        self.logs.append(line)
        try:
            with open(self.log_path, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except OSError:
            pass

    # ------------------------------------------------------- userdefault kv
    def _load_ud(self):
        if self._ud is None:
            try:
                with open(self.ud_path, encoding='utf-8') as f:
                    d = json.load(f)
                self._ud = d if isinstance(d, dict) else {}
            except Exception:
                self._ud = {}
        return self._ud

    def ud_get(self, key, default=''):
        v = self._load_ud().get(str(key))
        if v is None:
            return '' if default is None else str(default)
        return str(v)

    def ud_set(self, key, value):
        self._load_ud()[str(key)] = '' if value is None else str(value)
        self.flush()
        return True

    def ud_delete(self, key):
        self._load_ud().pop(str(key), None)
        self.flush()
        return True

    def flush(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.ud_path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(self._load_ud(), f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.ud_path)
        return True

    # --------------------------------------------------------- path + files
    def _rel(self, path: str) -> str:
        p = _posix(path)
        base = _posix(self.dir)
        if p.startswith(base):
            p = p[len(base):]
        parts = [x for x in p.split('/') if x not in ('', '.')]
        if any(x == '..' for x in parts):
            raise ValueError('拒绝越界路径: %r（只允许保存目录 %s 下）' % (path, base))
        return '/'.join(parts)

    def _abs(self, path: str) -> str:
        rel = self._rel(path)
        if not rel:
            return self.dir
        return os.path.join(self.dir, *rel.split('/'))

    def mkdir(self, path):
        os.makedirs(self._abs(path), exist_ok=True)
        return True

    def file_exists(self, path):
        try:
            return os.path.isfile(self._abs(path))
        except ValueError:
            return False

    def read_file(self, path):
        try:
            p = self._abs(path)
        except ValueError:
            return ''
        if not os.path.isfile(p):
            return ''
        with open(p, encoding='utf-8', errors='replace', newline='') as f:
            return f.read()

    def write_file(self, content, path):
        p = self._abs(path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write('' if content is None else str(content))
        os.replace(tmp, p)
        return True

    def delete_file(self, path):
        try:
            p = self._abs(path)
        except ValueError:
            return False
        if os.path.isfile(p):
            os.remove(p)
            return True
        return False

    # ------------------------------------------------------------- JMForLua
    def jm_encrypt(self, text, version=None, magic=None):
        """原版 JMForLua:encrypt：明文 -> ASCII hex（magic + AES-256-CBC，'0' 填充）。"""
        if text is None:
            return ''
        if not isinstance(text, str):
            text = str(text)
        if fz_crypto is None or not text:
            return text
        mg = magic if isinstance(magic, bytes) else (magic.encode('ascii') if isinstance(magic, str) else self.MAGIC)
        spec = fz_crypto.KNOWN.get(mg)
        if spec is None:
            return text
        try:
            out = fz_crypto.encrypt_with(text.encode('utf-8'), mg, spec['key'], spec['iv'])
            return out.decode('ascii')
        except Exception as e:  # noqa: BLE001
            self.log('[warn] jm_encrypt 失败，退回明文: %s' % e)
            return text

    def jm_decrypt(self, text):
        """原版 JMForLua:decrypt：自动识别魔数；非本容器（明文）原样返回。"""
        if text is None:
            return ''
        if not isinstance(text, str):
            text = str(text)
        s = ''.join(text.split())
        if len(s) < 12 or fz_crypto is None:
            return text
        try:
            raw = binascii.unhexlify(s)
        except (binascii.Error, ValueError):
            return text
        if len(raw) < 16 or len(raw[6:]) % 16:
            return text
        if raw[:6] not in fz_crypto.KNOWN:
            return text
        try:
            return fz_crypto.decrypt(s.encode('ascii')).decode('utf-8')
        except Exception:  # noqa: BLE001
            return text

    # ------------------------------------------------------------------ lua
    def lua_backend(self, L):
        """构造给 Lua 用的 _PC.storage 表（Python 可调用对象）。"""
        t = L.table()
        t['writable_path'] = lambda: _posix(self.dir) + '/'
        t['saves_dir'] = _posix(self.dir)
        t['ud_get'] = lambda k, d='': self.ud_get(k, d)
        t['ud_set'] = lambda k, v: self.ud_set(k, v)
        t['ud_delete'] = lambda k: self.ud_delete(k)
        t['flush'] = lambda: self.flush()
        t['mkdir'] = lambda p: self.mkdir(p)
        t['file_exists'] = lambda p: self.file_exists(p)
        t['read_file'] = lambda p: self.read_file(p)
        t['write_file'] = lambda content, p: self.write_file(content, p)
        t['delete_file'] = lambda p: self.delete_file(p)
        t['jm_encrypt'] = lambda s, ver=None: self.jm_encrypt(s, ver)
        t['jm_decrypt'] = lambda s: self.jm_decrypt(s)
        t['log'] = lambda msg: self.log(str(msg))
        return t

    def attach(self, L) -> 'Storage':
        """给运行时注入 _PC.storage 并重载 40_storage.lua（切到真实 DataBase/JMForLua/FileUtils）。"""
        g = L.globals()
        pc = g['_PC']
        if pc is None:
            pc = L.table()
            g['_PC'] = pc
        pc['storage'] = self.lua_backend(L)
        g['dofile'](_posix(SHIMS_DIR) + '/40_storage.lua')
        return self

    # ------------------------------------------------------- high-level save
    def save_role_data(self, L):
        """走原版 `User:saveRole()`（trimRoleData -> DataBase:setRoleData -> 加密落盘）。"""
        U = L.globals().User
        U['saveRole'](U)
        self.flush()

    def get_role_data(self, L):
        """走原版 `DataBase:getRoleData()`；返回 (lua_table_or_None)。"""
        DB = L.globals().DataBase
        return DB['getRoleData'](DB)

    def role_key_path(self) -> str:
        return os.path.join(self.lua_dir, _md5(ROLE_KEY))

    # ------------------------------------------------------------------ zip
    def export_zip(self, zip_path, role_data=None, extra=None) -> tuple:
        """导出 PC 备份包：manifest.json + RoleData.lua + userdefault.json（可选其它文件）。"""
        os.makedirs(os.path.dirname(os.path.abspath(zip_path)) or '.', exist_ok=True)
        files = []
        rp = self.role_key_path()
        manifest = {
            'format': SAVE_ZIP_FORMAT, 'version': SAVE_ZIP_VERSION,
            'created': int(time.time()), 'key': ROLE_KEY,
            'files': {},
        }
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
            if os.path.isfile(rp):
                with open(rp, 'rb') as f:
                    raw = f.read()
                z.writestr('RoleData.lua', raw)
                manifest['files']['RoleData.lua'] = {'md5': hashlib.md5(raw).hexdigest(), 'size': len(raw)}
                files.append('RoleData.lua')
            if os.path.isfile(self.ud_path):
                with open(self.ud_path, 'rb') as f:
                    raw = f.read()
                z.writestr('userdefault.json', raw)
                manifest['files']['userdefault.json'] = {'md5': hashlib.md5(raw).hexdigest(), 'size': len(raw)}
                files.append('userdefault.json')
            for arc, relp in (extra or {}).items():
                p = self._abs(relp)
                if os.path.isfile(p):
                    with open(p, 'rb') as f:
                        raw = f.read()
                    z.writestr(arc, raw)
                    files.append(arc)
            z.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=1).encode('utf-8'))
        return zip_path, files

    def import_zip(self, zip_path) -> dict:
        """导入存档包 -> {'format', 'role_data'(dict|None), 'files', 'source'}。

        支持三类：
          1. PC 备份包（本类 export_zip 产出）：manifest.json + RoleData.lua
          2. 官服账号备份 v2 包（jhserver/fz_api/save_transfer_v2.py 格式）：roles/<rid>/save.json
          3. 裸包：任意 *.lua / RoleData / RoleData.txt / *.json 能解成 RoleData 的
        导入只解析、不落盘；确认后用 apply_import(L, result) 写入当前 Storage。
        """
        out = {'format': 'unknown', 'files': [], 'role_data': None, 'source': _posix(zip_path)}
        with zipfile.ZipFile(zip_path, 'r') as z:
            names = z.namelist()
            out['files'] = names
            nl = {n.lower(): n for n in names}
            # 1) PC 备份包
            if 'manifest.json' in nl:
                try:
                    mf = json.loads(z.read(nl['manifest.json']).decode('utf-8'))
                except Exception:
                    mf = {}
                if mf.get('format') == SAVE_ZIP_FORMAT:
                    out['format'] = 'pc_save_zip'
                    data_name = nl.get('roledata.lua')
                    if data_name:
                        out['role_data'] = self.decode_role_text(z.read(data_name).decode('utf-8', 'replace'))
                    return out
            # 2) 官服/私服账号 v2 包
            role_jsons = sorted(n for n in names if n.startswith('roles/') and n.endswith('/save.json'))
            if role_jsons or ('account/account.json' in nl):
                out['format'] = 'account_archive_v2'
                pick = None
                if 'account/account.json' in nl:
                    try:
                        acc = json.loads(z.read(nl['account/account.json']).decode('utf-8'))
                        for s in (acc.get('slots') or []):
                            rid = str(s.get('roleId') or '')
                            cand = 'roles/%s/save.json' % rid
                            if cand in nl and int(s.get('index') or 0) == int(acc.get('active') or 0):
                                pick = nl[cand]
                                break
                    except Exception:
                        pick = None
                pick = pick or (nl[role_jsons[0].lower()] if role_jsons else None)
                if pick:
                    doc = json.loads(z.read(pick).decode('utf-8'))
                    if isinstance(doc, dict) and isinstance(doc.get('roleData'), dict):
                        doc = doc['roleData']
                    out['role_data'] = doc if isinstance(doc, dict) else None
                return out
            # 3) 裸包：找 lua/txt/json
            for cand in ('RoleData.lua', 'RoleData.txt', 'RoleData', 'roledata.lua', 'roledata.txt'):
                if cand.lower() in nl:
                    out['format'] = 'raw_zip'
                    out['role_data'] = self.decode_role_text(z.read(nl[cand.lower()]).decode('utf-8', 'replace'))
                    return out
            for n in names:
                low = n.lower()
                if low.endswith(('.lua', '.txt', '.json')):
                    text = z.read(n).decode('utf-8', 'replace')
                    if low.endswith('.json'):
                        try:
                            doc = json.loads(text)
                            if isinstance(doc, dict) and 'userid' in doc:
                                out['format'] = 'raw_zip'
                                out['role_data'] = doc
                                return out
                        except Exception:
                            pass
                    data = self.decode_role_text(text)
                    if isinstance(data, dict) and data.get('userid'):
                        out['format'] = 'raw_zip'
                        out['role_data'] = data
                        return out
        return out

    def decode_role_text(self, text):
        """加密(hex) 或明文 luaTable -> Python dict（借助当前运行时的 luaTableDecode）。"""
        if not text:
            return None
        plain = self.jm_decrypt(text)
        # 找或建一个带 shim 的运行时来解 luaTable（缓存复用）
        L = getattr(self, '_decode_L', None)
        if L is None:
            L = create_runtime()
            self._decode_L = L
        fn = L.globals()['luaTableDecode']
        try:
            res = fn(plain)
        except Exception:
            res = None
        if res is None:
            try:
                res = json.loads(plain)
            except Exception:
                res = None
        return lua_to_py(res) if res is not None else None

    def apply_role_data(self, L, role_data: dict):
        """把已解析的 role_data（Python dict）写回当前 Storage（走原版 DataBase:setRoleData）。"""
        DB = L.globals().DataBase
        DB['setRoleData'](DB, py_to_lua(L, role_data))
        self.flush()


def open_runtime(assets=None, saves_dir=None, attach=True):
    """建运行时并挂上真实存储（返回 (L, Storage)）。"""
    L = create_runtime(assets=assets)
    st = Storage(saves_dir)
    if attach:
        st.attach(L)
    return L, st


if __name__ == '__main__':
    L, st = open_runtime()
    g = L.globals()
    print('saves dir :', st.dir)
    print('DataBase  :', g.DataBase is not None, ' luaTableEncode:', g.luaTableEncode is not None,
          ' md5:', g.md5 is not None, ' JMForLua:', g.JMForLua is not None,
          ' FileUtils:', g.cc.FileUtils is not None)
    ct = st.jm_encrypt('{"userid":1,"name":"侠客"}')
    print('jm roundtrip:', st.jm_decrypt(ct) == '{"userid":1,"name":"侠客"}', 'cipher len', len(ct))
    enc = g.luaTableEncode(py_to_lua(L, {'a': 1, 'b': 'x', 'c': [1, 2, 3]}))
    print('luaTableEncode:', enc.replace('\n', ' ')[:80], '-> decode:',
          lua_to_py(g.luaTableDecode(enc)))
