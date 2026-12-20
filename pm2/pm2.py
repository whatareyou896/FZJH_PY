#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fzjh_re 二期（Phase 2）· 三会话项目管理 CLI（纯标准库，Windows 可用）

用法:  python pm2/pm2.py --help
状态机: todo -> claimed -> review -> done (reject: review -> claimed)

三个会话（角色）:
  dev-a  世界与战斗   只能 claim/submit 指派给自己的卡（--as dev-a）
  dev-b  角色与界面   同上（--as dev-b）
  qa     验收          只做 verify/accept/reject/gate；不写产品代码（--as qa）
  lead   用户          可 override（--as lead）

规则:
  1. 任务卡唯一契约: pm2/board.json + pm2/tasks/<ID>.md + pm2/CONTRACT.md
  2. 所有权: claim 冲突检测 + submit 越界扫描（对着 claim 快照）+ 只读区指纹
  3. 验收即命令: verify 退出码 0；accept 会重跑；gate 全量
  4. 做卡前读 CONTRACT.md；改接口要 ADR（pm2/decisions/）
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

PM_DIR = Path(os.environ.get("PM2_HOME") or Path(__file__).resolve().parent)
ROOT = Path(os.environ.get("PM2_ROOT") or PM_DIR.parent)
BOARD_PATH = PM_DIR / "board.json"
OWN_PATH = PM_DIR / "ownership.json"
CLAIMS_DIR = PM_DIR / "claims"
PROGRESS_DIR = PM_DIR / "progress"
LOGS_DIR = PM_DIR / "logs"
ACCEPT_DIR = PM_DIR / "accept"
REPORTS_DIR = PM_DIR / "reports"
ACTIVE_STATES = ("claimed", "review")
ROLES = ("dev-a", "dev-b", "qa", "lead")
_EXTRA_ENV: dict = {}
ROLE_NAMES = {"dev-a": "世界与战斗", "dev-b": "角色与界面", "qa": "验收", "lead": "lead"}


# ----------------------------------------------------------------- basics
def _utf8_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def load_board() -> dict:
    return json.loads(BOARD_PATH.read_text(encoding="utf-8"))


def save_board(b: dict) -> None:
    b["updated"] = _now()
    BOARD_PATH.write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")


def load_ownership() -> dict:
    return json.loads(OWN_PATH.read_text(encoding="utf-8"))


def task_by_id(b: dict, tid: str) -> dict:
    tid = tid.upper()
    for t in b["tasks"]:
        if t["id"].upper() == tid:
            return t
    raise SystemExit(f"[!] 未知任务 id: {tid}（python pm2/pm2.py status 看全部）")


# ----------------------------------------------------------------- path helpers
def _glob_to_re(g: str) -> re.Pattern:
    """* 不跨目录；** 跨目录（并吞掉随后的 /）。"""
    i, out = 0, ""
    while i < len(g):
        c = g[i]
        if c == "*":
            if g[i:i + 2] == "**":
                out += ".*"
                i += 2
                if i < len(g) and g[i] == "/":
                    i += 1
            else:
                out += "[^/]*"
                i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(c)
            i += 1
    return re.compile("^" + out + "$")


def match_any(rel: str, globs) -> bool:
    return any(_glob_to_re(g).match(rel) for g in globs)


def _sample(g: str) -> str:
    return g.replace("**/", "x/y/").replace("**", "x/y").replace("*", "x").replace("?", "x")


def overlap(globs_a, globs_b) -> bool:
    for a in globs_a:
        for b in globs_b:
            if a == b:
                return True
            sa, sb = _sample(a), _sample(b)
            if _glob_to_re(b).match(sa) or _glob_to_re(a).match(sb):
                return True
    return False


def _ignored(rel: str, ignore) -> bool:
    parts = rel.split("/")
    for ig in ignore:
        if "/" not in ig:
            if ig in parts or fnmatch.fnmatch(parts[-1], ig):
                return True
        elif fnmatch.fnmatch(rel, ig):
            return True
    return False


def index_scope(own: dict) -> dict:
    """scope_roots 下的文件指纹: rel -> size:mtime_ns。"""
    idx = {}
    ignore = own.get("ignore", [])
    for root in own.get("scope_roots", []):
        base = ROOT / root
        if not base.exists():
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if not _ignored(d, ignore)]
            for f in fn:
                p = Path(dp) / f
                rel = p.relative_to(ROOT).as_posix()
                if _ignored(rel, ignore):
                    continue
                try:
                    st = p.stat()
                except OSError:
                    continue
                idx[rel] = f"{st.st_size}:{st.st_mtime_ns}"
    return idx


def readonly_fingerprint(own: dict) -> dict:
    """只读区指纹（廉价）: name -> sha1(count|size|max_mtime)。"""
    out = {}
    for ro in own.get("readonly", []):
        base = ROOT / ro["path"]
        cnt = size = 0
        mx = 0
        if base.exists():
            if ro.get("mode") == "deep":
                for dp, _, fn in os.walk(base):
                    for f in fn:
                        try:
                            st = (Path(dp) / f).stat()
                        except OSError:
                            continue
                        cnt += 1
                        size += st.st_size
                        mx = max(mx, st.st_mtime_ns)
            else:
                for g in ro.get("globs", []):
                    for p in base.glob(g):
                        if not p.is_file():
                            continue
                        st = p.stat()
                        cnt += 1
                        size += st.st_size
                        mx = max(mx, st.st_mtime_ns)
        raw = f"{cnt}|{size}|{mx}".encode()
        out[ro["name"]] = {"hash": hashlib.sha1(raw).hexdigest(), "files": cnt, "bytes": size}
    return out


def ro_baseline_path() -> Path:
    return PM_DIR / "readonly_baseline.json"


def ensure_ro_baseline(own: dict, quiet: bool = True) -> dict:
    p = ro_baseline_path()
    cur = readonly_fingerprint(own)
    if not p.exists():
        p.write_text(json.dumps({"created": _now(), "fp": cur}, ensure_ascii=False, indent=2),
                     encoding="utf-8")
        if not quiet:
            print("[i] 已建立只读区基线:", {k: v["files"] for k, v in cur.items()})
    return cur


def check_ro(own: dict) -> list:
    p = ro_baseline_path()
    base = json.loads(p.read_text(encoding="utf-8"))["fp"] if p.exists() else {}
    cur = readonly_fingerprint(own)
    bad = []
    for k, v in cur.items():
        if k in base and base[k]["hash"] != v["hash"]:
            bad.append(f"{k}: 只读区指纹变化（{base[k]['files']}->{v['files']} 文件）")
    return bad


# ------------------------------------------------------------------- disp helpers
def _w(s: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def _pad(s: str, n: int) -> str:
    return s + " " * max(0, n - _w(s))


def _print_table(headers, rows):
    rows = [[str(c) for c in r] for r in rows]
    widths = [max([_w(str(h))] + [_w(r[i]) for r in rows]) for i, h in enumerate(headers)]
    print("  ".join(_pad(str(h), widths[i]) for i, h in enumerate(headers)))
    print("  ".join("-" * widths[i] for i in range(len(headers))))
    for r in rows:
        print("  ".join(_pad(r[i], widths[i]) for i in range(len(headers))))


# ------------------------------------------------------------------------- logic
def deps_done(b: dict, t: dict) -> tuple:
    idx = {x["id"]: x for x in b["tasks"]}
    todo = []
    for d in t.get("depends_on", []):
        x = idx.get(d)
        if x is None:
            todo.append(f"{d}(未知)")
        elif x["state"] != "done":
            todo.append(f"{d}({x['state']})")
    return (len(todo) == 0), todo


def active_tasks(b: dict):
    return [t for t in b["tasks"] if t["state"] in ACTIVE_STATES]


def conflicts_with_active(b: dict, t: dict, actor: str | None = None) -> list:
    """在途卡（claimed/review）与 t 的 owned_paths 重叠 → 冲突。
    同一开发者会话自己的卡不算冲突（单人串行，不会真并发改同一文件）。"""
    out = []
    for a in active_tasks(b):
        if a["id"] == t["id"]:
            continue
        if actor and a.get("owner") == actor and t.get("assignee") == actor:
            continue
        if overlap(t.get("owned_paths", []), a.get("owned_paths", [])):
            out.append(a)
    return out


def run_cmd(cmd: str, timeout: int = 1200) -> tuple:
    try:
        argv = shlex.split(cmd, posix=True)
    except ValueError as e:
        return 2, f"[cmd] 解析失败: {e}"
    if argv and argv[0].lower() in ("python", "python3"):
        argv[0] = sys.executable
    if len(argv) > 1 and "/" in argv[1] and not (ROOT / argv[1]).exists():
        return 255, f"[cmd] 脚本不存在: {argv[1]}"
    env = dict(os.environ)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    env.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.update(_EXTRA_ENV)
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace", env=env)
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if (p.stderr or "").strip() else "")
        return p.returncode, out
    except subprocess.TimeoutExpired:
        return 254, f"[cmd] 超时（>{timeout}s）"
    except OSError as e:
        return 253, f"[cmd] 执行失败: {e}"


def run_verify(t: dict, timeout: int = 1200) -> tuple:
    cmd = (t.get("verify") or "").strip()
    if not cmd:
        return 2, "[verify] 未配置自检命令"
    return run_cmd(cmd, timeout)


def save_log(tid: str, tail: str) -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%m%d-%H%M%S")
    p = LOGS_DIR / f"{tid}_{ts}.log"
    p.write_text(tail, encoding="utf-8")
    return p


def scope_report(b: dict, t: dict) -> dict:
    cp = CLAIMS_DIR / f"{t['id']}.json"
    snap = json.loads(cp.read_text(encoding="utf-8")).get("snapshot", {}) if cp.exists() else {}
    cur = index_scope(load_ownership())
    changed = sorted(k for k in set(snap) | set(cur) if snap.get(k) != cur.get(k))
    rep = {"own": [], "others": {}, "violations": []}
    act = active_tasks(b)
    for rel in changed:
        if match_any(rel, t.get("owned_paths", [])):
            rep["own"].append(rel)
            continue
        owner_task = None
        for a in act:
            if a["id"] != t["id"] and match_any(rel, a.get("owned_paths", [])):
                owner_task = a
                break
        if owner_task is None:
            rep["violations"].append(rel)
        else:
            rep["others"].setdefault(owner_task["id"], []).append(rel)
    return rep


def _actor(args, required=True):
    a = getattr(args, "actor", None)
    if not a:
        if required:
            raise SystemExit("[!] 缺少 --as <dev-a|dev-b|qa|lead>")
        return None
    if a not in ROLES:
        raise SystemExit(f"[!] 未知角色 {a}（可选 {', '.join(ROLES)}）")
    return a


# ------------------------------------------------------------------------ commands
def cmd_status(a):
    b = load_board()
    tasks = b["tasks"]
    actor = getattr(a, "actor", None)
    rows = []
    for t in tasks:
        if actor and t["assignee"] != actor and actor != "lead":
            continue
        rows.append([t["id"], t["assignee"], t["state"], f"{t.get('estimate_days', 0):g}",
                     str(len(t.get("review_notes") or [])),
                     t["title"][:44]])
    print(f"== {b.get('name', 'fzjh_re Phase 2')} · {len(tasks)} 卡 · updated {b.get('updated')} ==")
    _print_table(["ID", "assignee", "state", "d", "rev", "title"], rows)
    from collections import Counter
    cs = Counter(t["state"] for t in tasks)
    ds = sum(float(t.get("estimate_days", 0)) for t in tasks)
    dd = sum(float(t.get("estimate_days", 0)) for t in tasks if t["state"] == "done")
    print(f"\n  state: " + "  ".join(f"{k}={v}" for k, v in cs.items()) +
          f"   进度: {dd:g}/{ds:g} 人日")
    if isinstance(b.get("notes"), list) and b["notes"]:
        for n in b["notes"][-3:]:
            print("  note:", n)


def cmd_roster(a):
    b = load_board()
    print("== 三会话进度（roster） ==")
    for role in ("dev-a", "dev-b", "qa"):
        ts = [t for t in b["tasks"] if t["assignee"] == role]
        if not ts:
            continue
        done = sum(1 for t in ts if t["state"] == "done")
        d = sum(float(t.get("estimate_days", 0)) for t in ts)
        dd = sum(float(t.get("estimate_days", 0)) for t in ts if t["state"] == "done")
        by = {}
        for t in ts:
            by.setdefault(t["state"], []).append(t["id"])
        print(f"\n[{role}] {ROLE_NAMES.get(role, '')}  {done}/{len(ts)} 卡  {dd:g}/{d:g} 人日")
        for st in ("todo", "claimed", "review", "done"):
            if by.get(st):
                print(f"   {st:<8}: {', '.join(by[st])}")
        blk = [t["id"] for t in ts if t.get("blocked")]
        if blk:
            print(f"   blocked : {', '.join(blk)}")
    print()


def cmd_ready(a):
    b = load_board()
    actor = _actor(a, required=False)
    rows = []
    for t in b["tasks"]:
        if t["state"] != "todo" or t.get("blocked"):
            continue
        ok, todo = deps_done(b, t)
        if not ok:
            continue
        if actor and actor != "lead" and t["assignee"] != actor:
            continue
        conf = conflicts_with_active(b, t, actor if actor and actor != "lead" else None)
        rows.append([t["id"], t["assignee"], f"{t.get('estimate_days', 0):g}",
                     ("冲突:" + ",".join(x["id"] for x in conf)) if conf else "-",
                     t["title"][:52]])
    if not rows:
        print("（没有可领的卡；看 status / block 情况）")
        return
    _print_table(["ID", "assignee", "d", "conflict", "title"], rows)


def cmd_show(a):
    b = load_board()
    t = task_by_id(b, a.id)
    fp = PM_DIR / "tasks" / f"{t['id']}.md"
    if fp.exists():
        _utf8_stdout()
        print(fp.read_text(encoding="utf-8"))
    else:
        print(json.dumps(t, ensure_ascii=False, indent=2))
    if t.get("review_notes"):
        print("\n-- review_notes --")
        for n in t["review_notes"]:
            print(" ", n)


def cmd_claim(a):
    actor = _actor(a)
    b = load_board()
    t = task_by_id(b, a.id)
    if t["assignee"] != actor and actor != "lead":
        raise SystemExit(f"[!] {t['id']} 指派给 {t['assignee']}，当前 --as {actor} 不能领取")
    if t["state"] != "todo":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}，不能 claim（只有 todo 可领）")
    if t.get("blocked"):
        raise SystemExit(f"[!] {t['id']} 被 block: {t['blocked']}")
    ok, todo = deps_done(b, t)
    if not ok:
        raise SystemExit(f"[!] 依赖未完成: {', '.join(todo)}")
    conf = conflicts_with_active(b, t, actor if actor != "lead" else None)
    if conf and not getattr(a, "force", False):
        raise SystemExit("[!] 与在途卡 owning 路径重叠（等它完成，或 lead --as lead --force）:\n  " +
                         "\n  ".join(f"{x['id']} {x['state']} {x['title']}" for x in conf))
    t["state"] = "claimed"
    t["owner"] = actor
    t["claimed_at"] = _now()
    CLAIMS_DIR.mkdir(parents=True, exist_ok=True)
    (CLAIMS_DIR / f"{t['id']}.json").write_text(json.dumps({
        "id": t["id"], "owner": actor, "claimed_at": t["claimed_at"],
        "owned_paths": t.get("owned_paths", []), "snapshot": index_scope(load_ownership()),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    save_board(b)
    print(f"[ok] {t['id']} claimed by {actor}（state=claimed）")
    print("     下一步：读 pm2/tasks/%s.md 与 pm2/CONTRACT.md 对应段，开始在 owned_paths 内实现。" % t["id"])
    print("     完成后：写 pm2/progress/%s.md （>=20 字）→ python pm2/pm2.py submit %s --as %s" % (t["id"], t["id"], actor))


def cmd_submit(a):
    actor = _actor(a)
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "claimed":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}（只有 claimed 可 submit）")
    if t.get("owner") != actor and actor != "lead":
        raise SystemExit(f"[!] {t['id']} 的 owner 是 {t.get('owner')}，--as {actor} 不能提交")
    pf = PROGRESS_DIR / f"{t['id']}.md"
    if not pf.exists() or len(pf.read_text(encoding="utf-8", errors="replace").strip()) < 20:
        raise SystemExit(f"[!] 缺进度卡或内容 <20 字: {pf}（先写清楚：做了什么 / 怎么跑 / 未决问题）")
    rc, out = run_verify(t)
    logp = save_log(t["id"], out)
    print(f"[verify] {t['id']} rc={rc}  ({t.get('verify')})  log={logp.name}")
    if rc != 0:
        print(out[-1800:])
        raise SystemExit("[x] verify 未通过，不改变状态。修好后重新 submit。")
    rep = scope_report(b, t)
    if rep["violations"]:
        print("[!] 越界（不在任何在途卡 owned_paths 里的改动）：")
        for v in rep["violations"][:30]:
            print("   -", v)
        raise SystemExit("[x] 有越界改动：回滚/移到合适位置，或请 lead 补卡。")
    for oid, files in rep["others"].items():
        print(f"[i] 以下改动归因到在途 {oid}（不扣你的账）: {', '.join(files[:6])}" +
              (" …" if len(files) > 6 else ""))
    t["state"] = "review"
    t["owner"] = actor
    t["submitted_at"] = _now()
    save_board(b)
    print(f"[ok] {t['id']} → review（改动 {len(rep['own'])} 文件：{', '.join(rep['own'][:8])}）")
    print("     等 QA 验收：python pm2/pm2.py accept/reject %s --as qa" % t["id"])


def cmd_verify(a):
    b = load_board()
    t = task_by_id(b, a.id)
    rc, out = run_verify(t)
    save_log(t["id"], out)
    print(f"[verify] {t['id']} rc={rc}  {t.get('verify')}")
    print(out[-2500:])
    if rc != 0:
        sys.exit(1)


def cmd_accept(a):
    actor = _actor(a)
    if actor not in ("qa", "lead"):
        raise SystemExit(f"[!] 验收只能由 QA 做（--as qa / --as lead），当前 --as {actor}")
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "review":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}（只有 review 可 accept）")
    rc, out = run_verify(t)
    save_log(t["id"], out)
    print(f"[verify] 重跑 {t['id']} rc={rc}")
    if rc != 0:
        print(out[-1800:])
        raise SystemExit("[x] verify 重跑未通过，不能 accept（请 reject 并说明）")
    note = (getattr(a, "note", "") or "").strip()
    t["state"] = "done"
    t["closed_at"] = _now()
    t["accepted_by"] = actor
    t.setdefault("review_notes", []).append(f"ACCEPT by {actor} {_now()}" + (f": {note}" if note else ""))
    save_board(b)
    ACCEPT_DIR.mkdir(parents=True, exist_ok=True)
    (ACCEPT_DIR / f"{t['id']}.md").write_text(
        f"# ACCEPT · {t['id']} · {t['title']}\n\n- by: {actor}\n- time: {_now()}\n"
        f"- verify: `{t.get('verify')}` rc=0\n- note: {note or '（无）'}\n\n```\n{out[-1200:]}\n```\n",
        encoding="utf-8")
    print(f"[ok] {t['id']} accepted → done。让 dev 去领下一张（pm2.py ready --as {t['assignee']}）。")


def cmd_reject(a):
    actor = _actor(a)
    if actor not in ("qa", "lead"):
        raise SystemExit(f"[!] 打回只能由 QA 做（--as qa / --as lead），当前 --as {actor}")
    note = (getattr(a, "note", "") or "").strip()
    if len(note) < 5:
        raise SystemExit("[!] reject 必须写 --note（哪条 acceptance 不过 / 复现命令 / 期望 vs 实际）")
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "review":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}（只有 review 可 reject）")
    t["state"] = "claimed"
    t["owner"] = t["assignee"]
    t["rejects"] = int(t.get("rejects", 0)) + 1
    t["review_notes"] = (t.get("review_notes") or [])
    t["review_notes"].append(f"REJECT by {actor} {_now()}: {note}")
    save_board(b)
    print(f"[ok] {t['id']} → claimed（打回给 {t['assignee']}，第 {t['rejects']} 次）")
    print("     开发修完后重新 submit；QA 看 review_notes 确认已修。")


def cmd_block(a):
    actor = _actor(a)
    b = load_board()
    t = task_by_id(b, a.id)
    t["blocked"] = f"{a.reason} ({actor} {_now()})"
    save_board(b)
    print(f"[ok] {t['id']} blocked: {t['blocked']}")


def cmd_unblock(a):
    actor = _actor(a)
    b = load_board()
    t = task_by_id(b, a.id)
    t["blocked"] = None
    save_board(b)
    print(f"[ok] {t['id']} unblocked (by {actor})")


def cmd_gate(a):
    actor = _actor(a, required=False) or "lead"
    if actor not in ("qa", "lead"):
        raise SystemExit(f"[!] gate 由 QA 跑（--as qa）；当前 --as {actor}")
    b = load_board()
    own = load_ownership()
    fails = []
    nested = os.environ.get("PM2_IN_GATE") == "1"
    rev = [t for t in b["tasks"] if t["state"] == "review"]
    print(f"== GATE · review 卡 {len(rev)} 张 ==" + ("（嵌套：跳过逐卡 verify）" if nested else ""))
    if nested:
        rev = []
    for t in rev:
        rc, out = run_verify(t)
        print(f"  {t['id']:<6} {'PASS' if rc == 0 else 'FAIL rc=%d' % rc}")
        if rc != 0:
            fails.append(t["id"])
            save_log(t["id"] + "_gate", out)
    bad = check_ro(own)
    if bad:
        print("  [x] 只读区: " + "; ".join(bad))
        fails.append("readonly")
    else:
        print("  [ok] 只读区未动")
    gates = b.get("gates") or {}
    groups = [("fast", gates.get("fast") or [])]
    if getattr(a, "full", False):
        groups.append(("full", gates.get("full") or []))
    _EXTRA_ENV["PM2_IN_GATE"] = "1"
    try:
        for gname, cmds in groups:
            for cmd in cmds:
                rc, out = run_cmd(cmd)
                short = cmd.replace("D:/software/python/python ", "").replace("python ", "")
                print(f"  [gate:{gname}] {'PASS' if rc == 0 else 'FAIL rc=%d' % rc}  {short}")
                if rc != 0:
                    fails.append(f"{gname}:{short}")
                    print(out[-1200:])
    finally:
        _EXTRA_ENV.pop("PM2_IN_GATE", None)
    if fails:
        print("\n[x] GATE FAIL: " + ", ".join(fails))
        raise SystemExit(1)
    print("\n[ok] GATE PASS")


def cmd_report(a):
    b = load_board()
    tasks = b["tasks"]
    lines = [f"# fzjh_re 二期 状态报告 · {_now()}", "",
             f"- board updated: {b.get('updated')}",
             f"- 卡：{len(tasks)}　" + "　".join(
                 f"{k}={sum(1 for t in tasks if t['state'] == k)}"
                 for k in ("todo", "claimed", "review", "done"))]
    for role in ("dev-a", "dev-b", "qa"):
        ts = [t for t in tasks if t["assignee"] == role]
        if ts:
            dd = sum(float(t.get("estimate_days", 0)) for t in ts if t["state"] == "done")
            d = sum(float(t.get("estimate_days", 0)) for t in ts)
            lines.append(f"- {role}: {sum(1 for t in ts if t['state'] == 'done')}/{len(ts)} 卡, {dd:g}/{d:g} 人日")
    lines += ["", "| ID | assignee | state | 人日 | title | notes |", "|---|---|---|---:|---|---|"]
    for t in tasks:
        notes = " / ".join((t.get("review_notes") or [])[-2:])[:120].replace("|", "/")
        lines.append(f"| {t['id']} | {t['assignee']} | {t['state']} | {t.get('estimate_days', 0):g} | "
                     f"{t['title'].replace('|', '/')} | {notes} |")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    fp = REPORTS_DIR / ("status-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".md")
    fp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\n[ok] 已写", fp.relative_to(ROOT).as_posix())


def cmd_init(a):
    for d in (CLAIMS_DIR, PROGRESS_DIR, LOGS_DIR, ACCEPT_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    ensure_ro_baseline(load_ownership(), quiet=False)
    print("[ok] init done")


def main(argv=None):
    _utf8_stdout()
    ap = argparse.ArgumentParser(prog="pm2.py", description="fzjh_re 二期 · 三会话项目管理 CLI")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("status", help="任务板总览")
    p.add_argument("--as", dest="actor", default=None)
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("roster", help="三会话进度")
    p.set_defaults(func=cmd_roster)
    p = sub.add_parser("ready", help="可领取的卡")
    p.add_argument("--as", dest="actor", default=None)
    p.set_defaults(func=cmd_ready)
    p = sub.add_parser("show", help="看任务卡")
    p.add_argument("id")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("claim", help="领取卡（dev 用 --as 自己）")
    p.add_argument("id")
    p.add_argument("--as", dest="actor")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_claim)
    p = sub.add_parser("submit", help="提交（verify + 越界扫描）")
    p.add_argument("id")
    p.add_argument("--as", dest="actor")
    p.set_defaults(func=cmd_submit)
    p = sub.add_parser("verify", help="只跑 verify")
    p.add_argument("id")
    p.set_defaults(func=cmd_verify)
    p = sub.add_parser("accept", help="QA 验收通过")
    p.add_argument("id")
    p.add_argument("--as", dest="actor")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_accept)
    p = sub.add_parser("reject", help="QA 打回")
    p.add_argument("id")
    p.add_argument("--as", dest="actor")
    p.add_argument("--note", required=True)
    p.set_defaults(func=cmd_reject)
    p = sub.add_parser("block", help="标记阻塞")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.add_argument("--as", dest="actor")
    p.set_defaults(func=cmd_block)
    p = sub.add_parser("unblock", help="解除阻塞")
    p.add_argument("id")
    p.add_argument("--as", dest="actor")
    p.set_defaults(func=cmd_unblock)
    p = sub.add_parser("gate", help="里程碑闸门")
    p.add_argument("--as", dest="actor")
    p.add_argument("--full", action="store_true")
    p.set_defaults(func=cmd_gate)
    p = sub.add_parser("report", help="写状态报告")
    p.set_defaults(func=cmd_report)
    p = sub.add_parser("init", help="初始化目录与只读基线")
    p.set_defaults(func=cmd_init)

    a = ap.parse_args(argv)
    if not getattr(a, "func", None):
        ap.print_help()
        return 0
    a.func(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
