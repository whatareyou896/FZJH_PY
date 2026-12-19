# -*- coding: utf-8 -*-
"""存档导出 / 导入 —— 完整备份（跨安装包继承进度）。

背景
----
私服直接发成品 APK，玩家/老板换包时「覆盖安装」能保数据，但卸载重装、
换设备、清数据后就很难继承。这里把所有**玩家进度账本**打成一个 zip：

    state/saves/<canonical>.json     角色档（role + second）
    state/root/*_state.json          wallet 以外的服务端状态（物品/隐脉/拳脚/家园/活动…）
    state/users/<canonical>/*.json   账号目录：wallet.json / items.json / buffs.json …

`manifest.json` 记录每个文件的 sha256/大小、创建时间、canonical key；导入时先校验
全部哈希，再备份当前状态，最后原子替换。导入后写 `import_pending.json`：
`save_upload` 在它存在时忽略客户端旧档上传，直到下一次 `save_download` 下发导入档，
避免「刚导入就被客户端旧存档打回去」。

不导出的东西
------------
* `roles/full.json`：APK 自带模板，不是玩家进度；
* `test_packs.json` / `permissive_gap.json` / `client_items_extra.json`：
  由客户端资源表生成的内容，换包后应该用新包的；
* `backups/`、`saves/_quarantine/`：历史备份/隔离档，不是当前进度。
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import secrets
import shutil
import tempfile
import threading
import time
import zipfile

#: 导出/导入/删除串行化：服务端是 ThreadingHTTPServer，两个 GM 请求
#: 并发时可能一个在复制副本、另一个在删同名文件。
_LOCK = threading.RLock()

NAME = 'save_transfer'
TITLE = '存档导出/导入'
ENDPOINTS = ['save_export', 'save_import_list', 'save_import', 'save_delete']

FORMAT = 'fzjh-save-export'
VERSION = 1
EXPORT_SUBDIR = 'fzjh_backups'
MAX_TOTAL = 200 * 1024 * 1024
MAX_FILES = 500
# ★ 2026-10-26 加固：manifest.json 本身也限读，防止共享目录（Download/FZJH_Saves）
#   里的压缩炸弹在「打开导入列表」时就把进程内存打爆；正常 manifest 只有几 KB。
MAX_MANIFEST = 1 * 1024 * 1024
# ★ 2026-10-26 加固：import_pending 的最长有效期。标记只在 save_download 成功时
#   清除，一旦客户端此后一直没成功下载，save_upload 会永久静默丢弃上传却回
#   errcode=0 —— 玩家进度会无声丢失。超过这个时长就兜底清除并放行上传。
IMPORT_PENDING_TTL = 30 * 60
#: 导入事务日志。写入前的原始字节放在 backups/import_txn_<id>/，进程被杀后
#: 下一次启动/导出/导入入口会按日志恢复，避免留下半套存档。
TXN_JOURNAL = 'import_transaction.json'
TXN_DIR_PREFIX = 'import_txn_'
NAME_RE = re.compile(r'^fzjh_save_[0-9_]+\.zip$')
PREIMPORT_RE = re.compile(r'^fzjh_save_preimport_[0-9_]+\.zip$')
ARCHIVE_RE = re.compile(r'^fzjh_save_(preimport_)?[0-9_]+\.zip$')
#: 最近一次导出/导入的机器可读诊断；只保留最后一次，避免备份目录膨胀。
TRANSFER_REPORT = 'transfer_last_report.json'
SUPPORTED_VERSIONS = (1, 2)


def _json_digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                     separators=(',', ':')).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def detect_archive_version(manifest):
    """Return the format version, including old packages without ``version``.

    v1 packages only contain ``state/*`` paths; v2 packages contain
    ``account/`` or ``roles/``.  Older exporters omitted ``version`` entirely,
    so infer from the path layout instead of silently sending them to the v1
    importer (which would reject a v2 package).
    """
    if not isinstance(manifest, dict):
        return 0
    try:
        raw = int(manifest.get('version') or 0)
    except (TypeError, ValueError):
        raw = 0
    if raw in SUPPORTED_VERSIONS or raw > max(SUPPORTED_VERSIONS):
        return raw
    paths = [str(f.get('path') or '') for f in (manifest.get('files') or [])
             if isinstance(f, dict)]
    if any(p.startswith('account/') or p.startswith('roles/') for p in paths):
        return 2
    if any(p.startswith('state/') for p in paths):
        return 1
    return raw


def write_transfer_report(here, kind, payload):
    """Best-effort machine-readable diagnosis next to transaction journals."""
    try:
        import fz_api.identity as ID
        report = dict(payload or {})
        report.update({
            'kind': kind,
            'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'unix': int(time.time()),
        })
        out = os.path.join(os.path.abspath(here), 'backups', TRANSFER_REPORT)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        ID.write_json_atomic(out, report)
        return out
    except Exception:                                  # noqa: BLE001
        return ''


def _source_signature(path):
    st = os.stat(path)
    return (int(getattr(st, 'st_size', 0)),
            int(getattr(st, 'st_mtime_ns', int(st.st_mtime * 1e9))),
            int(getattr(st, 'st_ino', 0)))

# 根目录里不导出的 JSON（内容/模板/生成物）
EXCLUDE_ROOT = {
    'test_packs.json',
    'permissive_gap.json',
    'client_items_extra.json',
    'client_lua_overrides.json',
    'official_get_game_config.meta.json',
}

# 非 `*_state.json` 但属于玩家运行的 JSON
EXTRA_ROOT = {'homeland.json', 'intelligence.json'}


def _here(ctx):
    return ctx.deps.get('here') or os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))


def _rd():
    import fz_api.role_data as RD
    return RD


def _key():
    return _rd().canonical_key()


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _read_bytes_or_none(path):
    try:
        with open(path, 'rb') as f:
            return f.read()
    except FileNotFoundError:
        return None


def _replace_bytes(path, data):
    """Atomic byte write used by imports and rollback (same dir + fsync)."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.import_', dir=d or '.')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _restore_changed(changed, originals):
    """Put every touched path back from its pre-import bytes.

    ``changed`` must be appended **before** the mutation, so a write that
    replaces the file and then raises is still rolled back.  Missing originals
    are represented by ``None`` and are removed.
    """
    errors = []
    for target in reversed(changed):
        try:
            old = originals.get(target)
            if old is None:
                try:
                    os.remove(target)
                except FileNotFoundError:
                    pass
            else:
                _replace_bytes(target, old)
        except Exception as e:                              # noqa: BLE001
            errors.append('%s: %s' % (target, e))
    return errors


def _txn_rel(here, target):
    rel = os.path.relpath(os.path.abspath(target), os.path.abspath(here))
    if rel == '..' or rel.startswith('..' + os.sep) or os.path.isabs(rel):
        raise ValueError('事务目标越界：%s' % target)
    return rel


def _txn_begin(here, targets, preimport='', version=1):
    """Persist original bytes before an import mutates live files.

    The journal is written only after every original is safely on disk.  A
    process kill at any later point leaves either no journal (nothing touched)
    or an ``applying`` journal that ``recover_import`` can roll back.
    """
    here = os.path.abspath(here)
    backups = os.path.join(here, 'backups')
    os.makedirs(backups, exist_ok=True)
    ts = time.strftime('%Y%m%d_%H%M%S')
    txn_dir = tempfile.mkdtemp(prefix=TXN_DIR_PREFIX + ts + '_', dir=backups)
    records = []
    try:
        for i, target in enumerate(sorted(set(targets))):
            rel = _txn_rel(here, target)
            old = _read_bytes_or_none(target)
            name = ''
            if old is not None:
                name = 'orig_%04d.bin' % i
                _replace_bytes(os.path.join(txn_dir, name), old)
            records.append({'target': rel, 'file': name})
        journal = {
            'state': 'applying',
            'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'dir': os.path.basename(txn_dir),
            'preimport': preimport,
            'version': version,
            'targets': records,
        }
        path = os.path.join(here, TXN_JOURNAL)
        import fz_api.identity as ID
        ID.write_json_atomic(path, journal)
        return path, txn_dir
    except Exception:
        shutil.rmtree(txn_dir, ignore_errors=True)
        raise


def _txn_discard(path, txn_dir):
    try:
        os.remove(path)
    except OSError:
        pass
    shutil.rmtree(txn_dir, ignore_errors=True)


def _txn_commit(path, txn_dir):
    """Mark committed, then best-effort cleanup.  Never rolls back a commit."""
    with open(path, encoding='utf-8') as f:
        journal = json.load(f)
    if not isinstance(journal, dict):
        raise ValueError('导入事务日志损坏')
    journal['state'] = 'committed'
    journal['committedAt'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    import fz_api.identity as ID
    ID.write_json_atomic(path, journal)
    _txn_discard(path, txn_dir)


def recover_import(here):
    """Recover an interrupted import; safe to call at every entry point."""
    here = os.path.abspath(here)
    path = os.path.join(here, TXN_JOURNAL)
    if not os.path.isfile(path):
        return {'ok': True, 'recovered': False}
    try:
        with open(path, encoding='utf-8') as f:
            journal = json.load(f)
        if not isinstance(journal, dict):
            raise ValueError('导入事务日志损坏')
        txn_name = os.path.basename(str(journal.get('dir') or ''))
        if not txn_name.startswith(TXN_DIR_PREFIX):
            raise ValueError('事务目录名不合法')
        txn_dir = os.path.join(here, 'backups', txn_name)
        state = str(journal.get('state') or '')
        if state == 'committed':
            _txn_discard(path, txn_dir)
            return {'ok': True, 'recovered': False, 'committed': True}
        if state != 'applying':
            raise ValueError('事务状态未知：%s' % state)
        restored, errors = [], []
        for item in journal.get('targets') or []:
            if not isinstance(item, dict):
                errors.append('事务条目异常')
                continue
            target = os.path.join(here, str(item.get('target') or ''))
            try:
                _txn_rel(here, target)
                name = os.path.basename(str(item.get('file') or ''))
                if name:
                    with open(os.path.join(txn_dir, name), 'rb') as f:
                        _replace_bytes(target, f.read())
                else:
                    try:
                        os.remove(target)
                    except FileNotFoundError:
                        pass
                restored.append(target)
            except Exception as e:                      # noqa: BLE001
                errors.append('%s: %s' % (target, e))
        if errors:
            return {'ok': False, 'error': '; '.join(errors), 'backup': txn_dir}
        _txn_discard(path, txn_dir)
        return {'ok': True, 'recovered': True, 'restored': restored,
                'journal': path}
    except Exception as e:                          # noqa: BLE001
        return {'ok': False, 'error': str(e), 'journal': path}


def _verify_archive(path):
    """Re-read a written backup and verify every manifest entry.

    A backup is only useful if its manifest describes the bytes actually in
    the zip.  The writer streams each source once and hashes that stream, then
    this function independently re-reads the result.  A changed/short/truncated
    archive is rejected instead of being returned as a "successful" backup.
    """
    try:
        with zipfile.ZipFile(path) as z:
            manifest = _read_manifest(z)
            if not isinstance(manifest, dict):
                raise ValueError('manifest 不是对象')
            files = manifest.get('files')
            if not isinstance(files, list):
                raise ValueError('manifest 没有文件清单')
            if len(files) > MAX_FILES:
                raise ValueError('文件数超限：%d' % len(files))
            names = set(z.namelist())
            seen = set()
            total = 0
            for item in files:
                if not isinstance(item, dict):
                    raise ValueError('manifest 文件项异常')
                arc = str(item.get('path') or '')
                if not arc or arc in seen:
                    raise ValueError('manifest 条目为空或重复：%s' % arc)
                seen.add(arc)
                if arc not in names:
                    raise ValueError('zip 缺文件：%s' % arc)
                h = hashlib.sha256()
                size = 0
                with z.open(arc) as src:
                    while True:
                        block = src.read(1024 * 1024)
                        if not block:
                            break
                        size += len(block)
                        total += len(block)
                        h.update(block)
                        if total > MAX_TOTAL:
                            raise ValueError('解压后总大小超限')
                if size != int(item.get('size') or 0):
                    raise ValueError('大小不符：%s' % arc)
                if h.hexdigest() != str(item.get('sha256') or ''):
                    raise ValueError('sha256 不符：%s' % arc)
            return manifest, ''
    except Exception as e:                                  # noqa: BLE001
        return None, '备份校验失败：%s' % e


def _zip_info(arc):
    info = zipfile.ZipInfo(arc, time.localtime()[:6])
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def _zip_stream(z, arc, fh):
    """Write one source stream into the zip while hashing the same bytes."""
    h = hashlib.sha256()
    size = 0
    with z.open(_zip_info(arc), 'w') as dst:
        while True:
            block = fh.read(1024 * 1024)
            if not block:
                break
            size += len(block)
            h.update(block)
            dst.write(block)
    return size, h.hexdigest()


def _write_archive(ctx, manifest, entries, blobs=None, name='', prefix='fzjh_save_',
                   readme=''):
    """Write a backup from one stable stream per entry, then verify it.

    v1 used to hash a source file, then call ``ZipFile.write(src, arc)`` later.
    A concurrent save between those two operations produced a manifest that did
    not describe the archived bytes, so the backup could not be imported by its
    own verifier.  Here each file is streamed once, the manifest is built from
    those exact bytes, and the finished archive is independently re-read.
    """
    dirs = _export_dirs(ctx)
    if not dirs:
        return None, '没有可写备份目录'
    target_dir = dirs[0]
    try:
        os.makedirs(target_dir, exist_ok=True)
    except OSError as e:
        return None, '无法创建备份目录：%s' % e
    if not name:
        name = '%s%s.zip' % (prefix, time.strftime('%Y%m%d_%H%M%S'))
    path = os.path.join(target_dir, name)
    if os.path.exists(path):
        base, ext = os.path.splitext(name)
        for i in range(2, 99):
            p = os.path.join(target_dir, '%s_%d%s' % (base, i, ext))
            if not os.path.exists(p):
                path = p
                break
        else:
            return None, '同一秒的备份过多，请稍后重试'

    entries = list(entries or [])
    blobs = dict(blobs or {})
    arcs = [arc for arc, _ in entries] + list(blobs)
    if len(set(arcs)) != len(arcs):
        return None, '备份文件路径重复'
    if len(arcs) > MAX_FILES:
        return None, '文件数超限：%d' % len(arcs)
    if any(arc == 'manifest.json' or arc == 'README.txt' for arc in arcs):
        return None, '备份文件路径冲突'

    started = time.monotonic()
    source_stats = {}
    try:
        for _, src in entries:
            source_stats[src] = _source_signature(src)
        planned = sum(source_stats[src][0] for src in source_stats)
        planned += sum(len(data) for data in blobs.values())
    except OSError as e:
        return None, '读取备份源文件失败：%s' % e
    if planned > MAX_TOTAL:
        return None, '备份总大小超过 %d 字节，无法可靠导入' % MAX_TOTAL

    files = []
    # Write beside the final name and rename only after verification.  A kill
    # mid-export must not leave a hand-editable half zip in the backup list.
    tmp_path = path + '.part'
    try:
        with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED,
                             compresslevel=6) as z:
            total = 0
            for arc, src in entries:
                with open(src, 'rb') as f:
                    size, digest = _zip_stream(z, arc, f)
                total += size
                if total > MAX_TOTAL:
                    raise ValueError('备份总大小超过上限')
                files.append({'path': arc, 'size': size, 'sha256': digest})
            for arc, data in blobs.items():
                size, digest = _zip_stream(z, arc, io.BytesIO(data))
                total += size
                if total > MAX_TOTAL:
                    raise ValueError('备份总大小超过上限')
                files.append({'path': arc, 'size': size, 'sha256': digest})
            manifest = dict(manifest)
            manifest['files'] = files
            z.writestr('README.txt', readme)
            # Manifest last: it describes all streams that were just written.
            z.writestr('manifest.json',
                       json.dumps(manifest, ensure_ascii=False, indent=1))
    except Exception as e:                                  # noqa: BLE001
        try:
            os.remove(tmp_path)
        except Exception:                                   # noqa: BLE001
            pass
        return None, '写 zip 失败：%s' % e

    # All source files were streamed at different instants.  Re-stat after the
    # archive is complete; if any source changed we must not publish a package
    # that claims to be one consistent snapshot.  The caller can retry.
    changed = []
    for src, before in source_stats.items():
        try:
            now = _source_signature(src)
        except OSError as e:
            changed.append('%s（无法重新读取：%s）' % (src, e))
            continue
        if now != before:
            changed.append(src)
    if changed:
        try:
            os.remove(tmp_path)
        except Exception:                                   # noqa: BLE001
            pass
        return None, '导出期间源文件发生变化，已拒绝不完整快照（请重试）：%s' % (
            '; '.join(changed[:5]))

    # Flush the completed zip itself before it becomes visible.
    try:
        with open(tmp_path, 'rb') as f:
            os.fsync(f.fileno())
    except OSError:
        pass

    verified, err = _verify_archive(tmp_path)
    if verified is None:
        try:
            os.remove(tmp_path)
        except Exception:                                   # noqa: BLE001
            pass
        return None, '导出校验失败：%s' % err
    try:
        os.replace(tmp_path, path)
    except Exception as e:                                  # noqa: BLE001
        try:
            os.remove(tmp_path)
        except Exception:                                   # noqa: BLE001
            pass
        return None, '备份落盘失败：%s' % e
    # Best-effort directory flush; Windows cannot open directories this way.
    try:
        fd = os.open(target_dir, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass
    elapsed_ms = int((time.monotonic() - started) * 1000)
    diagnostics = {
        'format': verified.get('format', ''),
        'version': verified.get('version', ''),
        'createdAt': verified.get('createdAt', ''),
        'sourceFiles': len(entries),
        'blobFiles': len(blobs),
        'totalFiles': len(files),
        'manifestSha256': _json_digest(verified),
        'snapshotStable': True,
        'elapsedMs': elapsed_ms,
    }
    return {'path': path, 'paths': [path], 'name': os.path.basename(path),
            'size': os.path.getsize(path), 'files': len(files),
            'manifest': verified, 'diagnostics': diagnostics}, ''


def _backup_dirs(ctx):
    """所有可扫描目录，包括旧版本留下的副本。"""
    here = _here(ctx)
    dirs = []
    # 手机外部私有目录（USB/文件管理器可见，不需要存储权限）
    for base in ('/sdcard/Android/data/com.xhtt.app.fzjh/files',
                 '/storage/emulated/0/Android/data/com.xhtt.app.fzjh/files'):
        if os.path.isdir(base):
            dirs.append(os.path.join(base, EXPORT_SUBDIR))
    # 下载目录（部分系统允许）
    for base in ('/sdcard/Download', '/storage/emulated/0/Download'):
        if os.path.isdir(base):
            dirs.append(os.path.join(base, 'FZJH_Saves'))
    # 应用沙箱兜底
    dirs.append(os.path.join(here, 'backups', 'exports'))
    # ★ 2026-10-28：按 realpath 去重。Android 上 `/sdcard/...` 与
    #   `/storage/emulated/0/...` 常是同一物理目录的别名；只用字符串比较
    #   会把同一个文件算成两份，删除时第一次删掉、第二次报不存在。
    out, seen = [], set()
    for d in dirs:
        try:
            rp = os.path.realpath(d)
        except OSError:
            rp = d
        if rp in seen:
            continue
        seen.add(rp)
        out.append(d)
    return out


def _export_dirs(ctx):
    """只向首个可写目录导出，避免手工删除后由隐藏副本复活。"""
    for d in _backup_dirs(ctx):
        try:
            os.makedirs(d, exist_ok=True)
            if os.access(d, os.W_OK):
                return [d]
        except OSError:
            continue
    return []


def _read_manifest(zf):
    """读取 manifest.json（限读，防压缩炸弹）。超过 MAX_MANIFEST 抛 ValueError。"""
    with zf.open('manifest.json') as f:
        raw = f.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError('manifest.json 超过 %d 字节' % MAX_MANIFEST)
    return json.loads(raw.decode('utf-8'))


def _root_name_ok(n):
    """根目录中的文件名是否属于「玩家进度」。

    ★ 2026-10-26 加固：导出和导入共用同一条规则。原先导入只拦 `..`，
    `state/root/<n>` 会直接映射到 jhserver 根目录，一个构造包就能覆盖
    `fz_boot_server.py` 之类的服务端源码；现在导入也要求 `_state.json`
    或 EXTRA_ROOT，并且拒绝 EXCLUDE_ROOT 里的生成物。
    """
    return (n.endswith('.json') and n not in EXCLUDE_ROOT
            and (n.endswith('_state.json') or n in EXTRA_ROOT))


def _root_entries(here):
    out = []
    for n in sorted(os.listdir(here)):
        if not _root_name_ok(n):
            continue
        p = os.path.join(here, n)
        if os.path.isfile(p):
            out.append(('state/root/' + n, p))
    return out


def _user_entries(ctx, here):
    user_dir = os.path.join(here, 'data', 'users', _key())
    out = []
    if not os.path.isdir(user_dir):
        return out
    for n in sorted(os.listdir(user_dir)):
        if not n.endswith('.json'):
            continue
        p = os.path.join(user_dir, n)
        if os.path.isfile(p):
            out.append(('state/users/' + n, p))
    return out


def _collect(ctx):
    here = _here(ctx)
    key = _key()
    save = os.path.join(here, 'saves', key + '.json')
    if not os.path.isfile(save):
        return None, '找不到规范角色档 saves/%s.json' % key
    entries = [('state/saves/' + key + '.json', save)]
    entries += _root_entries(here)
    entries += _user_entries(ctx, here)
    # Newer legacy-mode servers keep the current role's fist ledgers in a
    # role bucket even before the global scope migration has run.
    try:
        from fz_api import fist_main
        state_path, userid = fist_main._legacy_state_path(ctx)
        state_dir = os.path.dirname(state_path)
        role_id = os.path.basename(os.path.dirname(state_dir))
        if not re.fullmatch(r'[A-Za-z0-9_-]{2,64}', role_id):
            raise ValueError('角色标识不合法')
        for name in ('fist_main_state.json', 'fist_liangong_state.json'):
            path = os.path.join(state_dir, name)
            if not os.path.isfile(path):
                continue
            with open(path, encoding='utf-8') as f:
                state = json.load(f)
            if not isinstance(state, dict) or str(state.get('roleUserid') or '') != str(userid):
                raise ValueError('%s 的角色归属不匹配' % name)
            entries.append(('state/role/%s/%s' % (role_id, name), path))
    except Exception as e:
        return None, '无法确认角色挂机状态：%s' % e
    return entries, ''


def _write_zip(ctx, entries, name):
    manifest = {
        'format': FORMAT,
        'version': VERSION,
        'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'canonicalKey': _key(),
        'userid': str(_rd().PRIVATE_USERID),
    }
    readme = (
        '放置江湖 · 私服完整存档备份\n\n'
        '导入：GM 工具 → 一键功能 → 存档导入（选择备份）\n'
        '不要在本包运行期间手工改 state/ 里的文件。\n'
        'manifest.json 记录了每个文件的 sha256，导入前会全部校验。\n'
    )
    return _write_archive(ctx, manifest, entries, {}, name=name, readme=readme)


def _export(ctx, prefix='fzjh_save_'):
    entries, err = _collect(ctx)
    if entries is None:
        return None, err
    name = '%s%s.zip' % (prefix, time.strftime('%Y%m%d_%H%M%S'))
    return _write_zip(ctx, entries, name)


def _scan(ctx):
    # 同名文件不一定是副本：按内容分组，避免删除或导入另一份档案。
    rows, groups = [], {}
    dirs = [d for d in _backup_dirs(ctx) if os.path.isdir(d)]
    for d in dirs:
        for n in sorted(os.listdir(d), reverse=True):
            if not ARCHIVE_RE.fullmatch(n):
                continue
            p = os.path.join(d, n)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            try:
                digest = _sha256(p)
                stat = os.stat(p)
            except OSError:
                continue
            try:
                with zipfile.ZipFile(p) as z:
                    m = _read_manifest(z)
                if not isinstance(m, dict):
                    m = {}
            except Exception:                               # noqa: BLE001
                m = {}
            key = (n, digest)
            if key in groups:
                groups[key]['copies'] += 1
                continue
            roles = m.get('roles') if isinstance(m.get('roles'), list) else []
            roles = [r for r in roles if isinstance(r, dict)]
            row = {
                'name': n, 'dir': d, 'path': p, 'sha256': digest,
                'size': stat.st_size, 'mtime': int(stat.st_mtime),
                'createdAt': m.get('createdAt', ''),
                'canonicalKey': m.get('canonicalKey', ''),
                'userid': m.get('displayUserid', m.get('userid', '')),
                'roles': roles,
                'version': detect_archive_version(m),
                'manifestVersion': m.get('version', ''),
                'files': len(m.get('files')) if isinstance(m.get('files'), list) else 0,
                'auto': n.startswith('fzjh_save_preimport_'), 'copies': 1,
            }
            groups[key] = row
            rows.append(row)
    rows.sort(key=lambda r: r['mtime'], reverse=True)
    return rows


def _find_zip(ctx, name, digest=''):
    if not ARCHIVE_RE.fullmatch(name or '') or name != os.path.basename(name):
        return None
    matches = []
    for d in _backup_dirs(ctx):
        p = os.path.join(d, name)
        if os.path.islink(p) or not os.path.isfile(p):
            continue
        try:
            actual = _sha256(p)
        except OSError:
            continue
        if not digest or digest == actual:
            matches.append((p, actual))
    # 旧调用未提供摘要时，只有同名文件内容一致才允许操作。
    if not matches or len({item[1] for item in matches}) != 1:
        return None
    return matches[0][0]


def _safe_name(name):
    return bool(name) and '/' not in name and '\\' not in name and '..' not in name


def _target_of(ctx, here, arc):
    """把 manifest 里的 state/... 映射到当前设备的实际路径。"""
    key = _key()
    if arc.startswith('state/saves/'):
        n = arc[len('state/saves/'):]
        if not _safe_name(n):
            return None
        return os.path.join(here, 'saves', key + '.json')
    if arc.startswith('state/root/'):
        n = arc[len('state/root/'):]
        if not _safe_name(n) or not _root_name_ok(n):
            return None
        return os.path.join(here, n)
    if arc.startswith('state/users/'):
        n = arc[len('state/users/'):]
        if not _safe_name(n):
            return None
        return os.path.join(here, 'data', 'users', key, n)
    if arc.startswith('state/role/'):
        parts = arc[len('state/role/'):].split('/')
        if (len(parts) != 2 or not re.fullmatch(r'[A-Za-z0-9_-]{2,64}', parts[0])
                or parts[1] not in ('fist_main_state.json', 'fist_liangong_state.json')):
            return None
        import fz_api.identity as ID
        return ID.role_state_path(ctx, parts[1], parts[0])
    return None


def _import_v1_migrated(ctx, planned):
    """Convert a validated v1 snapshot into a v2 snapshot for the active slot.

    v1 contains one role and flat wallet/state files. Start from the current v2
    snapshot so that importing it does not discard the other slots, then use
    the same validated, transactional restore path as a normal v2 import.
    """
    import fz_api.identity as ID
    import fz_api.scopes as S
    import fz_api.wallet as W
    import fz_api.inherit_skin as IS
    import fz_api.save_transfer_v2 as V2

    try:
        legacy = {arc: json.loads(data.decode('utf-8')) for arc, _, data in planned}
        saves = [v for k, v in legacy.items() if k.startswith('state/saves/')]
        if len(saves) != 1:
            return None, 'v1 备份必须包含一份角色档'
        save = saves[0]
        role = save[0] if isinstance(save, list) and save else save
        if not isinstance(role, dict) or not role:
            return None, 'v1 角色档格式异常'

        baseline, err = V2.export_zip(ctx, prefix='fzjh_save_preimport_')
        if baseline is None:
            return None, '导入前备份失败，已中止：%s' % err
        with zipfile.ZipFile(baseline['path']) as z:
            manifest = _read_manifest(z)
            blobs = {f['path']: z.read(f['path']) for f in manifest['files']}
        doc = json.loads(blobs['account/account.json'].decode('utf-8'))
        slot_no = int(doc.get('active') or ID.active_slot(ctx) or 1)
        slots = doc.setdefault('slots', [])
        slot = next((s for s in slots if isinstance(s, dict)
                     and int(s.get('index') or 0) == slot_no), None)
        if slot is None:
            slot = {'index': slot_no}
            slots.append(slot)
        rid = str(slot.get('roleId') or '')
        if not rid or rid in ('empty', 'legacy'):
            rid = ID.new_role_id(ID.account_id(ctx), role.get('userid'))
        uid = int(role.get('userid') or slot.get('userid') or ID.active_userid(ctx) or 0)
        slot.update({'roleId': rid, 'file': rid + '.json', 'userid': uid,
                     'pendingUserid': 0})
        doc['active'] = slot_no
        doc['displayUserid'] = uid
        doc['slots_bought'] = max(int(doc.get('slots_bought') or 0), len(slots))
        blobs['account/account.json'] = V2._json_bytes(doc)

        # v1 is a snapshot, so absent account files/keys must not retain newer
        # values. The flat wallet belongs to this role; retain other buckets.
        for name in V2.ACCOUNT_FILES:
            if name != 'wallet.json':
                blobs.pop('account/' + name, None)
        for name in S.MIXED_FILES:
            blobs.pop('account/mixed/' + name, None)
        previous_wallet = json.loads(blobs.get('account/wallet.json', b'{}').decode('utf-8'))
        previous_wallet = previous_wallet if isinstance(previous_wallet, dict) else {}
        roles = previous_wallet.get('roles')
        roles = roles if isinstance(roles, dict) else {}
        roles.pop(rid, None)
        previous_wallet.update({'currencies': {}, 'roles': roles,
                                'schema_version': W.SCHEMA_VERSION})
        blobs['account/wallet.json'] = V2._json_bytes(previous_wallet)

        # Read the live record rather than its sanitized export: other roles'
        # lineage must survive a one-role v1 import, including old-format data.
        inherit_path = os.path.join(ID.account_dir(ctx), 'inherit_skin_state.json')
        try:
            with open(inherit_path, encoding='utf-8') as f:
                prior_inherit = json.load(f)
        except FileNotFoundError:
            prior_inherit = {}
        if not isinstance(prior_inherit, dict):
            raise ValueError('现有传承账不是 JSON 对象')
        IS._ensure_role_players(ctx, prior_inherit)
        # ★ 2026-11-23（玩家反馈「存档无法导入」）：全新安装/从未进入过原角色时
        #   `inherit_skin_state.json` 可能不存在或没有 `rolePlayers`，旧逻辑直接
        #   抛「请先进入原角色」导致任何 v1 备份都导入失败。这里为本次导入的
        #   角色位补一个空归属；有历史数据的账号仍走 `_ensure_role_players` 的迁移。
        if not isinstance(prior_inherit.get('rolePlayers'), dict):
            prior_inherit['rolePlayers'] = {}
        if rid:
            prior_inherit['rolePlayers'].setdefault(rid, {})
        prior_inherit.setdefault('rolePlayers', {}).pop(rid, None)
        prior_inherit['players'] = {}
        blobs['account/inherit_skin_state.json'] = V2._json_bytes(prior_inherit)

        # Replace the active role's whole state, preserving all other roles.
        prefix = 'roles/%s/' % rid
        for name in list(blobs):
            if name.startswith(prefix):
                del blobs[name]
        blobs[prefix + 'save.json'] = V2._json_bytes(save)
        blobs[prefix + 'meta.json'] = V2._json_bytes({
            'roleId': rid, 'accountId': ID.account_id(ctx), 'displayUserid': uid,
            'slot': slot_no, 'source': 'v1-import', 'createTime': int(time.time()),
        })
        for arc, value in legacy.items():
            if arc.startswith('state/root/'):
                name = arc[len('state/root/'):]
                if name in S.MIXED_FILES:
                    if not isinstance(value, dict):
                        raise ValueError('%s 不是 JSON 对象' % arc)
                    keep = S.MIXED_FILES[name]
                    blobs['account/mixed/' + name] = V2._json_bytes(
                        {k: v for k, v in value.items() if k in keep})
                    blobs[prefix + 'state/' + name] = V2._json_bytes(
                        {k: v for k, v in value.items() if k not in keep})
                elif name in S.ROLE_FILES:
                    blobs[prefix + 'state/' + name] = V2._json_bytes(value)
                elif name == 'inherit_skin_state.json':
                    old_players = value.get('players', {}) if isinstance(value, dict) else {}
                    old_player = old_players.get(ID.account_id(ctx)) if isinstance(old_players, dict) else None
                    if not isinstance(old_player, dict) and isinstance(old_players, dict) and len(old_players) == 1:
                        old_player = next(iter(old_players.values()))
                    old_player = old_player if isinstance(old_player, dict) else {}
                    players = prior_inherit.setdefault('players', {})
                    players[ID.account_id(ctx)] = {k: v for k, v in old_player.items()
                                                  if k in ('uiThemes', 'usedUiId')}
                    role_players = prior_inherit.setdefault('rolePlayers', {})
                    role_players[rid] = {k: v for k, v in old_player.items()
                                         if k not in ('uiThemes', 'usedUiId')}
                    role_players[rid]['nextRole'] = None
                    role_players[rid]['heir'] = None
                    role_players[rid].pop('heirName', None)
                    blobs['account/inherit_skin_state.json'] = V2._json_bytes(prior_inherit)
                elif name not in ('account_archive_state.json', 'identity_migration_state.json'):
                    blobs['legacy/root/' + name] = V2._json_bytes(value)
            elif arc.startswith('state/users/'):
                name = arc[len('state/users/'):]
                if name == 'buffs.json':
                    blobs[prefix + 'state/buffs.json'] = V2._json_bytes(value)
                elif name == 'wallet.json':
                    if not isinstance(value, dict):
                        raise ValueError('wallet.json 不是 JSON 对象')
                    old_cur = value.get('currencies') or {}
                    if not isinstance(old_cur, dict):
                        raise ValueError('wallet currencies 不是 JSON 对象')
                    previous = json.loads(blobs.get('account/wallet.json', b'{}').decode('utf-8'))
                    roles = previous.get('roles', {}) if isinstance(previous, dict) else {}
                    roles = roles if isinstance(roles, dict) else {}
                    roles[rid] = {'currencies': {k: v for k, v in old_cur.items()
                                                  if k not in W.ACCOUNT_CURRENCIES}}
                    value['currencies'] = {k: v for k, v in old_cur.items()
                                           if k in W.ACCOUNT_CURRENCIES}
                    value['roles'] = roles
                    value['schema_version'] = W.SCHEMA_VERSION
                    blobs['account/wallet.json'] = V2._json_bytes(value)
                elif name in V2.ACCOUNT_FILES:
                    blobs['account/' + name] = V2._json_bytes(value)

        # Explicitly scoped ledgers override the ambiguous old global files.
        for arc, value in legacy.items():
            if arc.startswith('state/role/'):
                name = arc.rsplit('/', 1)[-1]
                if not isinstance(value, dict) or str(value.get('roleUserid') or '') != str(uid):
                    raise ValueError('%s 的角色归属不匹配' % arc)
                blobs[prefix + 'state/' + name] = V2._json_bytes(value)

        manifest['files'] = [{'path': k, 'size': len(v),
                              'sha256': hashlib.sha256(v).hexdigest()}
                             for k, v in blobs.items()]
        with tempfile.TemporaryDirectory(prefix='fz_v1_import_') as tmp:
            converted = os.path.join(tmp, 'converted.zip')
            with zipfile.ZipFile(converted, 'w', zipfile.ZIP_DEFLATED) as z:
                z.writestr('manifest.json', V2._json_bytes(manifest))
                for name, data in blobs.items():
                    z.writestr(name, data)
            return V2.import_zip(ctx, converted)
    except Exception as e:                              # noqa: BLE001
        return None, '转换 v1 备份失败：%s' % e


def _import_zip(ctx, path):
    here = _here(ctx)
    started = time.monotonic()
    try:
        zf = zipfile.ZipFile(path)
    except Exception as e:                                  # noqa: BLE001
        return None, '打不开 zip：%s' % e
    with zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES:
            return None, '文件数超限：%d' % len(infos)
        if sum(i.file_size for i in infos) > MAX_TOTAL:
            return None, '解压后总大小超限'
        try:
            manifest = _read_manifest(zf)
        except Exception as e:                              # noqa: BLE001
            return None, 'manifest 读取失败：%s' % e
        if manifest.get('format') != FORMAT:
            return None, '不是本私服的存档备份'
        try:
            manifest_version = int(manifest.get('version') or 0)
        except (TypeError, ValueError):
            return None, '备份版本字段不是整数：%r' % manifest.get('version')
        if manifest_version > VERSION:
            return None, '备份版本 %s 高于当前服务端' % manifest.get('version')
        files = manifest.get('files')
        if not isinstance(files, list) or not files:
            return None, 'manifest 没有文件清单'
        # ★ 2026-10-26 加固：上限必须挂在**清单条数**上。原先只数 zip 条目，
        #   manifest 里把同一个条目重复列 N 次就能把内存放大 N 倍
        #   （zf.read 每次都返回一份新 bytes，planned 一直留到写盘之后），
        #   还会把同一目标重复重写 N 次。
        if len(files) > MAX_FILES:
            return None, 'manifest 文件清单超限：%d' % len(files)

        names = set(zf.namelist())
        planned = []
        total = 0
        seen_arc = set()
        seen_target = set()
        for f in files:
            if not isinstance(f, dict):
                return None, 'manifest 文件项异常'
            arc = str(f.get('path') or '')
            target = _target_of(ctx, here, arc)
            if target is None:
                return None, '非法导出路径：%s' % arc
            if arc in seen_arc:
                return None, 'manifest 重复条目：%s' % arc
            seen_arc.add(arc)
            if target in seen_target:
                return None, 'manifest 条目映射到同一目标：%s' % arc
            seen_target.add(target)
            if arc not in names:
                return None, 'zip 缺文件：%s' % arc
            data = zf.read(arc)
            if len(data) != int(f.get('size') or 0):
                return None, '大小不符：%s' % arc
            if hashlib.sha256(data).hexdigest() != f.get('sha256'):
                return None, 'sha256 不符：%s' % arc
            planned.append((arc, target, data))
            total += len(data)
            if total > MAX_TOTAL:
                return None, '解压后总大小超限'

    save_arcs = [arc for arc, _, _ in planned if arc.startswith('state/saves/')]
    if len(save_arcs) != 1:
        return None, '备份必须包含且只包含一份角色档'

    scoped = [(arc, data) for arc, _, data in planned if arc.startswith('state/role/')]
    if scoped:
        try:
            saves = [json.loads(data.decode('utf-8')) for arc, _, data in planned
                     if arc.startswith('state/saves/')]
            if len(saves) != 1:
                raise ValueError('备份必须包含一份角色档')
            role = saves[0][0] if isinstance(saves[0], list) and saves[0] else saves[0]
            userid = str(role.get('userid') or '') if isinstance(role, dict) else ''
            role_ids = set()
            seen_names = set()
            for arc, data in scoped:
                parts = arc.split('/')
                state = json.loads(data.decode('utf-8'))
                if (not userid or not isinstance(state, dict)
                        or str(state.get('roleUserid') or '') != userid
                        or parts[-1] in seen_names):
                    raise ValueError('角色账本归属或数量不一致')
                seen_names.add(parts[-1])
                role_ids.add(parts[-2])
            if len(role_ids) != 1:
                raise ValueError('角色账本不属于同一个角色')
        except Exception as e:
            return None, '角色账本校验失败：%s' % e

    import fz_api.identity as ID
    if ID.is_migrated(ctx):
        return _import_v1_migrated(ctx, planned)

    # 先备份当前状态，备份失败就不导入
    pre, err = _export(ctx, prefix='fzjh_save_preimport_')
    if pre is None:
        return None, '导入前备份失败，已中止：%s' % err

    # Block old client uploads before replacing any part of the server archive.
    pending_path = os.path.join(here, 'import_pending.json')
    targets = [target for _, target, _ in planned]
    originals = {p: _read_bytes_or_none(p) for p in set(targets) | {pending_path}}
    try:
        txn_path, txn_dir = _txn_begin(here, set(targets) | {pending_path},
                                      pre.get('path', ''), version=1)
    except Exception as e:                              # noqa: BLE001
        return None, '无法创建导入事务，已中止：%s（导入前备份：%s）' % (
            e, pre.get('path', ''))
    changed = []
    restored = []
    last_arc = 'import_pending.json'
    try:
        # Append before mutating: a write that replaces the file and then
        # raises must still be rolled back.
        changed.append(pending_path)
        ID.write_json_atomic(pending_path, new_pending(path, pre.get('path', '')))
        for arc, target, data in planned:
            last_arc = arc
            changed.append(target)
            _replace_bytes(target, data)
            restored.append(arc)
        _txn_commit(txn_path, txn_dir)
    except Exception as e:                              # noqa: BLE001
        rollback_errors = _restore_changed(changed, originals)
        if rollback_errors:
            return None, '写入 %s 失败：%s；回滚失败：%s（导入前备份：%s）' % (
                last_arc, e, '; '.join(rollback_errors), pre.get('path', ''))
        _txn_discard(txn_path, txn_dir)
        return None, '写入 %s 失败：%s；已回滚，原档未改变（导入前备份：%s）' % (
            last_arc, e, pre.get('path', ''))

    try:
        _rd()._CACHE.clear()
    except Exception:                                       # noqa: BLE001
        pass

    diag = {
        'archive': os.path.basename(path),
        'archiveSize': os.path.getsize(path),
        'archiveSha256': _sha256(path),
        'formatVersion': int(manifest.get('version') or 1),
        'detectedVersion': detect_archive_version(manifest),
        'files': len(restored),
        'preimport': pre.get('path', ''),
        'stages': ['validate', 'preimport', 'journal', 'write', 'commit'],
        'transaction': 'committed',
        'elapsedMs': int((time.monotonic() - started) * 1000),
    }
    report = write_transfer_report(here, 'import-v1', diag)
    return {'restored': restored, 'preimport': pre.get('path'),
            'need_restart': True, 'files': len(restored),
            'diagnostics': diag, 'report': report}, ''



def new_pending(path, preimport='', version=1):
    return {'at': int(time.time()), 'name': os.path.basename(path),
            'preimport': preimport, 'version': version,
            'receipt': secrets.token_hex(24)}


def pending_receipt(here):
    """Return a stable receipt; upgrade an unexpired pre-receipt marker."""
    p = os.path.join(here, 'import_pending.json')
    if not os.path.exists(p):
        return ''
    with open(p, encoding='utf-8') as f:
        pending = json.load(f)
    if not isinstance(pending, dict):
        raise ValueError('导入标记损坏')
    receipt = pending.get('receipt')
    if not isinstance(receipt, str) or not re.fullmatch(r'[0-9a-f]{48}', receipt):
        import fz_api.identity as ID
        receipt = secrets.token_hex(24)
        pending['receipt'] = receipt
        ID.write_json_atomic(p, pending)
    return receipt


def complete_pending(here, receipt):
    """Acknowledge only the same import, after its role is saved on the server."""
    if receipt and secrets.compare_digest(pending_receipt(here), receipt):
        os.remove(os.path.join(here, 'import_pending.json'))
        return True
    return False


def pending_active(here):
    """Unconfirmed new imports stay protected; legacy markers retain their TTL."""
    p = os.path.join(here, 'import_pending.json')
    if not os.path.exists(p):
        return False, ''
    try:
        with open(p, encoding='utf-8') as f:
            pending = json.load(f) or {}
            if isinstance(pending.get('receipt'), str) and pending['receipt']:
                return True, ''
            at = int(pending.get('at') or 0)
    except Exception:                                       # noqa: BLE001
        at = 0
    now = int(time.time())
    reason = ''
    if at <= 0:
        reason = '标记没有有效时间戳'
    elif now - at > IMPORT_PENDING_TTL:
        reason = '标记已超时 %d 分钟' % ((now - at) // 60)
    if not reason:
        return True, ''
    try:
        os.remove(p)
    except Exception:                                       # noqa: BLE001
        pass
    return False, reason


def _recover_or_fail(ctx, endpoint):
    try:
        r = recover_import(_here(ctx))
    except Exception as e:                          # noqa: BLE001
        r = {'ok': False, 'error': str(e)}
    if not r.get('ok'):
        return ctx.fail('上一次导入未完成，自动恢复失败：%s' % r.get('error'),
                        '★ %s：事务恢复失败 %s' % (endpoint, r.get('error')))
    return None


def _ep_export(ctx):
    # 未迁移的角色状态仍在旧路径，必须使用 v1 收集器。
    version = 0
    with _LOCK:
        recovered = _recover_or_fail(ctx, 'save_export')
        if recovered is not None:
            return recovered
        try:
            import fz_api.identity as _ID
            if _ID.is_migrated(ctx):
                import fz_api.save_transfer_v2 as _V2
                version = 2
                r, err = _V2.export_zip(ctx)
            else:
                version = 1
                r, err = _export(ctx)
        except Exception as e:                          # noqa: BLE001
            r, err = None, '导出异常：%s' % e
    if r is None:
        report = write_transfer_report(_here(ctx), 'export-failed', {
            'version': version, 'error': err})
        return ctx.fail(err, '★ save_export：%s' % err,
                        data={'stage': 'export', 'version': version,
                              'report': report})
    return ctx.ok(r, '★ 存档导出 v%d：%s（%d 个文件，%d 字节）'
                  % (version, r['path'], r['files'], r['size']))


def _ep_import_list(ctx):
    with _LOCK:
        recovered = _recover_or_fail(ctx, 'save_import_list')
        if recovered is not None:
            return recovered
        rows = _scan(ctx)
    return ctx.ok({'list': rows}, '★ 存档备份：%d 个' % len(rows))


def _ep_delete(ctx):
    """删除选中内容及其同名同内容副本，保留同名异包。"""
    name = str(ctx.param('name') or '').strip()
    # 只接受纯文件名：拒绝目录/路径/`..`/换行。`fullmatch` 比 `match` 严，
    # 避免 `fzjh_save_x.zip\n` 这类名字绕过 `$`（Python 的 $ 允许末尾换行）。
    if (not name or name != os.path.basename(name)
            or not _safe_name(name) or not ARCHIVE_RE.fullmatch(name)):
        return ctx.fail('备份名不合法', '★ save_delete：name=%r' % name)
    digest = str(ctx.param('sha256') or '').strip().lower()
    if digest and not re.fullmatch(r'[0-9a-f]{64}', digest):
        return ctx.fail('备份摘要不合法', '★ save_delete：sha256 无效')
    deleted, errors = [], []
    with _LOCK:
        if not digest:
            selected = _find_zip(ctx, name)
            if not selected:
                return ctx.fail('备份不存在或同名内容不同，请刷新列表', '★ save_delete：备份不唯一')
            digest = _sha256(selected)
        for d in _backup_dirs(ctx):
            p = os.path.join(d, name)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            try:
                if _sha256(p) != digest:
                    continue
                os.remove(p)
                deleted.append(p)
            except FileNotFoundError:
                continue
            except Exception as e:                          # noqa: BLE001
                errors.append('%s: %s' % (p, e))
    if errors:
        return ctx.fail('副本删除不完整（已删除 %d 个）：%s' % (len(deleted), '；'.join(errors)),
                        '★ save_delete 失败：%s' % '；'.join(errors), errcode=1)
    if not deleted:
        return ctx.fail('找不到备份：%s' % name,
                        '★ save_delete：目录里没有 %s' % name)
    note = '★ 已删除备份 %s（%d 个副本%s）' % (
        name, len(deleted), '；失败 %s' % '；'.join(errors) if errors else '')
    return ctx.ok({'name': name, 'deleted': deleted, 'count': len(deleted),
                   'failed': errors}, note)


def _ep_import(ctx):
    name = str(ctx.param('name') or '').strip()
    if (not name or name != os.path.basename(name)
            or not _safe_name(name) or not ARCHIVE_RE.fullmatch(name)):
        return ctx.fail('备份名不合法', '★ save_import：name=%r' % name,
                        data={'stage': 'validate', 'backup': name})
    digest = str(ctx.param('sha256') or '').strip().lower()
    if digest and not re.fullmatch(r'[0-9a-f]{64}', digest):
        return ctx.fail('备份摘要不合法', '★ save_import：sha256 无效',
                        data={'stage': 'validate', 'backup': name})
    version = 0
    with _LOCK:
        recovered = _recover_or_fail(ctx, 'save_import')
        if recovered is not None:
            return recovered
        p = _find_zip(ctx, name, digest)
        if not p:
            return ctx.fail('备份不存在、内容已变化或同名内容不同，请刷新列表',
                            '★ save_import：备份不存在或不唯一 %s' % name,
                            data={'stage': 'locate', 'backup': name,
                                  'sha256': digest})
        # ★ 2026-10-27：按 manifest 版本分流；v1 旧包继续走旧导入。
        # 老导出器可能没有 version 字段，按 account/roles/state 路径推断。
        try:
            with zipfile.ZipFile(p) as z:
                _m = _read_manifest(z)
            version = detect_archive_version(_m)
        except Exception:                          # noqa: BLE001
            version = 0
        if version >= 2:
            import fz_api.save_transfer_v2 as _V2
            r, err = _V2.import_zip(ctx, p)
        else:
            r, err = _import_zip(ctx, p)
    if r is None:
        report = write_transfer_report(_here(ctx), 'import-failed', {
            'backup': name, 'sha256': digest, 'detectedVersion': version,
            'error': err})
        return ctx.fail(err, '★ save_import：%s' % err,
                        data={'stage': 'import', 'backup': name,
                              'sha256': digest, 'version': version,
                              'report': report})
    return ctx.ok(r, '★ 存档导入完成 v%s：%d 个文件；请重启游戏'
                  % ('2' if version >= 2 else '1', r.get('files', 0)))


def handle(ctx):
    if ctx.endpoint == 'save_export':
        return _ep_export(ctx)
    if ctx.endpoint == 'save_import_list':
        return _ep_import_list(ctx)
    if ctx.endpoint == 'save_import':
        return _ep_import(ctx)
    if ctx.endpoint == 'save_delete':
        return _ep_delete(ctx)
    return None
