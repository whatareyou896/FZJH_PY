#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fzjh Python 客户端重构 · 项目管理 CLI（纯标准库，Windows 可用）

用法:  python pm/pm.py --help
状态机: todo -> claimed -> review -> done   （任意状态可 block/unblock）

设计要点（详见 pm/README.md）:
  1. 任务卡是唯一契约:  pm/board.json（机器读）+ pm/tasks/<ID>.md（agent 读）
  2. 所有权代替口头约定: 每个任务只允许改 owned_paths 里的文件；越界由提交时的差异扫描拦住
  3. 验收即命令:        每个任务一条 verify 命令，退出码 0 才算完成
  4. 主干单写者:        claim 时检测与在途任务的路径重叠，重叠则拒绝（--force 可越权）
  5. 状态在文件里:      board.json / claims/*.json / progress/*.md / shim_requests/*.lua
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
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

PM_DIR = Path(__file__).resolve().parent
ROOT = PM_DIR.parent  # fzjh_re
BOARD_PATH = PM_DIR / "board.json"
OWN_PATH = PM_DIR / "ownership.json"
CLAIMS_DIR = PM_DIR / "claims"
PROGRESS_DIR = PM_DIR / "progress"
SHIM_DIR = PM_DIR / "shim_requests"
LOGS_DIR = PM_DIR / "logs"
DAILY_DIR = PM_DIR / "daily"

ACTIVE_STATES = ("claimed", "review")
MILESTONES = {"M0", "M1", "M2", "M3", "M4"}
# 里程碑 = 一组任务全部 done（依赖里写 M1/M2 时按此展开；展开时排除任务自身，避免自指死锁）
MILESTONE_DEFS = {
    "M0": [],
    "M1": ["CORE-00", "CORE-01", "CORE-02", "CORE-03", "CORE-04", "CORE-05", "CORE-06", "CORE-07",
           "MOD-01", "MOD-02", "MOD-04", "MOD-05", "MOD-06"],
    "M2": ["M1", "UI-01", "UI-02", "UI-03", "UI-04", "INT-01", "INT-02", "INT-03"],
    "M3": ["M2", "MOD-03", "MOD-07", "MOD-08", "MOD-09", "MOD-10"],
    "M4": ["M3", "UI-05"],
}


# ----------------------------------------------------------------------------- io
def _utf8_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _today() -> str:
    return date.today().isoformat()


def load_board() -> dict:
    return json.loads(BOARD_PATH.read_text(encoding="utf-8"))


def save_board(b: dict) -> None:
    b["updated"] = _now()
    BOARD_PATH.write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")


def load_ownership() -> dict:
    return json.loads(OWN_PATH.read_text(encoding="utf-8"))


def task_by_id(b: dict, tid: str) -> dict:
    for t in b["tasks"]:
        if t["id"] == tid.upper():
            return t
    raise SystemExit(f"[!] 未知任务 id: {tid}（可用 `pm.py status` 查看全部）")


# ------------------------------------------------------------------ path helpers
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
    s = g.replace("**/", "x/y/").replace("**", "x/y").replace("*", "x").replace("?", "x")
    return s


def overlap(globs_a, globs_b) -> bool:
    """两个任务的所有权是否可能踩到同一文件（启发式：互相用样本路径试探）。"""
    for a in globs_a:
        for b in globs_b:
            if a == b:
                return True
            sa, sb = _sample(a), _sample(b)
            if _glob_to_re(b).match(sa) or _glob_to_re(a).match(sb):
                return True
            # 同一个具体文件
            if "*" not in a and "*" not in b:
                continue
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
    """pc_client 下的文件指纹: rel -> size:mtime_ns（相对 ROOT）。"""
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
    """只读区指纹（廉价版）: name -> sha1(count|size|max_mtime)。"""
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
            else:  # glob（只看指定文件，避免把私服运行期目录算进来）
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
        p.write_text(json.dumps({"created": _now(), "fp": cur}, ensure_ascii=False, indent=2), encoding="utf-8")
        if not quiet:
            print("[i] 已建立只读区基线:", {k: v["files"] for k, v in cur.items()})
        return cur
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


def _print_table(headers, rows, widths=None):
    if widths is None:
        widths = [max(_w(str(h)), *(_w(str(r[i])) for r in rows)) if rows else _w(str(h)) for i, h in enumerate(headers)]
    print("  ".join(_pad(str(h), widths[i]) for i, h in enumerate(headers)))
    print("  ".join("-" * widths[i] for i in range(len(headers))))
    for r in rows:
        print("  ".join(_pad(str(c), widths[i]) for i, c in enumerate(r)))


# ------------------------------------------------------------------------- logic
def _expand(dep: str, self_id: str, seen=None) -> list:
    """把依赖项（任务 id 或里程碑）展开成具体任务 id 列表（不含 self）。"""
    if dep not in MILESTONE_DEFS:
        return [] if dep == self_id else [dep]
    seen = seen or set()
    if dep in seen:
        return []
    seen.add(dep)
    out = []
    for d in MILESTONE_DEFS[dep]:
        if d == self_id:
            continue
        if d in MILESTONE_DEFS:
            out.extend(_expand(d, self_id, seen))
        elif d != self_id:
            out.append(d)
    return out


def deps_done(b: dict, t: dict) -> tuple:
    """返回 (是否满足, 未满足的依赖列表)。里程碑 M0..M4 按其定义展开。"""
    todo = []
    idx = {x["id"]: x for x in b["tasks"]}
    for d in t.get("depends_on", []):
        for xid in _expand(d, t["id"]):
            x = idx.get(xid)
            if x is None:
                todo.append(f"{xid}(未知)")
            elif x["state"] != "done":
                todo.append(f"{xid}({x['state']})")
    # 去重保序
    todo = list(dict.fromkeys(todo))
    return (len(todo) == 0), todo


def is_ready(b: dict, t: dict) -> bool:
    ok, _ = deps_done(b, t)
    return t["state"] == "todo" and ok and not t.get("blocked")


def active_tasks(b: dict):
    return [t for t in b["tasks"] if t["state"] in ACTIVE_STATES]


def conflicts_with_active(b: dict, t: dict) -> list:
    out = []
    for a in active_tasks(b):
        if a["id"] == t["id"]:
            continue
        if overlap(t.get("owned_paths", []), a.get("owned_paths", [])):
            out.append(a)
    return out


def run_verify(t: dict, timeout: int = 900) -> tuple:
    """返回 (rc, 输出)。verify 为空视为失败。"""
    cmd = (t.get("verify") or "").strip()
    if not cmd:
        return 2, "[verify] 未配置自检命令（在 board.json 的 verify 字段填写）"
    try:
        argv = shlex.split(cmd, posix=True)
    except ValueError as e:
        return 2, f"[verify] 命令解析失败: {e}"
    exe = argv[0]
    if not Path(exe).exists() and exe.lower() in ("python", "python3"):
        argv[0] = sys.executable
    target = argv[1] if len(argv) > 1 else ""
    if target and "/" in target and not (ROOT / target).exists():
        return 255, f"[verify] 自检脚本不存在: {target}（请先产出并提交该脚本）"
    try:
        p = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        out = (p.stdout or "") + (("\n[stderr]\n" + p.stderr) if (p.stderr or "").strip() else "")
        return p.returncode, out
    except subprocess.TimeoutExpired:
        return 254, f"[verify] 超时（>{timeout}s）"
    except OSError as e:
        return 253, f"[verify] 执行失败: {e}"


def save_log(tid: str, tail: str) -> Path:
    LOGS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%m%d-%H%M%S")
    p = LOGS_DIR / f"{tid}_{ts}.log"
    p.write_text(tail, encoding="utf-8")
    return p


def scope_report(b: dict, own: dict, t: dict) -> dict:
    """把当前 pc_client 的变化归因到在途任务；返回 {'own': [...], 'others': {id: [...]}, 'violations': [...]}"""
    cp = CLAIMS_DIR / f"{t['id']}.json"
    snap = json.loads(cp.read_text(encoding="utf-8"))["snapshot"] if cp.exists() else {}
    cur = index_scope(own)
    changed = sorted(k for k in set(snap) | set(cur) if snap.get(k) != cur.get(k))
    rep = {"own": [], "others": {}, "violations": []}
    act = active_tasks(b)
    for rel in changed:
        owner_task = None
        for a in act:
            if match_any(rel, a.get("owned_paths", [])):
                owner_task = a
                break
        if owner_task is None:
            rep["violations"].append(rel)
        elif owner_task["id"] == t["id"]:
            rep["own"].append(rel)
        else:
            rep["others"].setdefault(owner_task["id"], []).append(rel)
    return rep


# ----------------------------------------------------------------------- commands
def cmd_status(a):
    b = load_board()
    tasks = b["tasks"]
    rows = []
    for t in tasks:
        flag = ("B" if t.get("blocked") else ("*" if is_ready(b, t) else ""))
        rows.append([t["id"], t["wave"], t["state"], t.get("owner") or "-", t["estimate_days"], flag, t["title"][:24]])
    _print_table(["ID", "波次", "状态", "owner", "人日", "标记", "标题"], rows)
    st = {}
    for t in tasks:
        st[t["state"]] = st.get(t["state"], 0) + 1
    done_days = sum(t["estimate_days"] for t in tasks if t["state"] == "done")
    total = sum(t["estimate_days"] for t in tasks)
    print(f"\n  合计 {len(tasks)} 张卡 / {total:g} 人日；已完成 {done_days:g} 人日；状态: " + ", ".join(f"{k}={v}" for k, v in sorted(st.items())))
    print("  标记: * = 可立即领取(ready)   B = 被阻塞(blocked)")
    if (PM_DIR / "readonly_baseline.json").exists():
        bad = check_ro(load_ownership())
        if bad:
            print("\n  [!] 只读区异常: " + "; ".join(bad))


def cmd_ready(a):
    b = load_board()
    rd = [t for t in b["tasks"] if is_ready(b, t)]
    if not rd:
        print("（没有可领取的任务：要么都已领取/完成，要么依赖未满足）")
        return
    for t in rd:
        print(f"  {t['id']:<8} {t['wave']:<4} {t['estimate_days']:>5}g  {t['title']}")
    print(f"\n  共 {len(rd)} 张；领取: python pm/pm.py claim <ID> --agent <名字>")


def cmd_show(a):
    b = load_board()
    t = task_by_id(b, a.id)
    print(f"# {t['id']} · {t['title']}\n")
    print(f"  状态: {t['state']}   owner: {t.get('owner') or '-'}   波次: {t['wave']}   估时: {t['estimate_days']} 人日")
    print(f"  依赖: {', '.join(t['depends_on']) or '无'}   verify: {t['verify']}")
    if t.get("blocked"):
        print(f"  阻塞: {t['blocked']}")
    print("  所有权:")
    for p in t["owned_paths"]:
        print(f"    - {p}")
    print("  交付物:")
    for d in t["deliverables"]:
        print(f"    - {d}")
    print("  验收:")
    for d in t["acceptance"]:
        print(f"    - {d}")
    if t.get("notes"):
        print("  备注:")
        for n in t["notes"]:
            print(f"    - {n}")


def cmd_claim(a):
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "todo":
        raise SystemExit(f"[!] {t['id']} 当前状态 {t['state']}，不能领取（只有 todo 可领）。")
    ok, miss = deps_done(b, t)
    if not ok and not a.force:
        raise SystemExit(f"[!] 依赖未满足: {', '.join(miss)}（--force 可强行领取）")
    conf = conflicts_with_active(b, t)
    if conf and not a.force:
        print("[!] 路径所有权与在途任务重叠，拒绝领取（--force 可越权）:")
        for c in conf:
            print(f"    - {c['id']} [{c['state']}] owner={c.get('owner')} {c['title']}")
        raise SystemExit(1)
    own = load_ownership()
    ensure_ro_baseline(own)
    t["state"] = "claimed"
    t["owner"] = a.agent
    t["claimed_at"] = _now()
    if a.force:
        t["notes"].append(f"{_now()} claim --force by {a.agent}")
    save_board(b)
    CLAIMS_DIR.mkdir(exist_ok=True)
    (CLAIMS_DIR / f"{t['id']}.json").write_text(json.dumps({
        "id": t["id"], "owner": a.agent, "claimed_at": t["claimed_at"],
        "owned_paths": t["owned_paths"], "snapshot": index_scope(own)
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] {t['id']} -> claimed by {a.agent}")
    print(f"     卡片: pm/tasks/{t['id']}.md")
    print(f"     收尾: 写 pm/progress/{t['id']}.md 后 `python pm/pm.py submit {t['id']}`")


def cmd_submit(a):
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "claimed":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}，只有 claimed 才能提交（review 状态等总头 accept）。")
    own = load_ownership()
    problems = []

    # 1) 进度卡
    card = PROGRESS_DIR / f"{t['id']}.md"
    if not card.exists() or len(card.read_text(encoding="utf-8").strip()) < 20:
        problems.append(f"缺进度卡: pm/progress/{t['id']}.md（≤30 行：做了什么/怎么跑/未决 shim 缺口）")

    # 2) 越界扫描
    rep = scope_report(b, own, t)
    if rep["violations"]:
        problems.append("越界改动（不属于任何在途任务的 owned_paths）: " + ", ".join(rep["violations"][:12]) +
                        (" …" if len(rep["violations"]) > 12 else ""))
    bad_ro = check_ro(own)
    if bad_ro:
        problems.append("只读区被改动: " + "; ".join(bad_ro))

    # 3) 自检命令
    rc, out = run_verify(t)
    logp = save_log(t["id"], out)
    if rc != 0:
        problems.append(f"自检未通过 rc={rc}（日志 {logp.relative_to(ROOT).as_posix()}）")

    # 4) shim 请求 / 进度
    reqs = sorted(p.name for p in SHIM_DIR.glob("*.lua")) if SHIM_DIR.exists() else []

    print(f"== submit {t['id']} ==")
    print(f"  改动(自己的): {len(rep['own'])} 个文件" + (f" -> {', '.join(rep['own'][:8])}" if rep['own'] else ""))
    if rep["others"]:
        print("  同时在途的别人改动(信息): " + "; ".join(f"{k}: {len(v)}" for k, v in rep["others"].items()))
    if rc == 0:
        tail = [l for l in out.strip().splitlines() if l.strip()][-6:]
        print("  自检输出(尾):")
        for l in tail:
            print("    | " + l)
    if problems:
        print("\n[x] 未通过：")
        for p in problems:
            print("    - " + p)
        raise SystemExit(1)
    t["state"] = "review"
    t["submitted_at"] = _now()
    save_board(b)
    print(f"\n[ok] {t['id']} -> review。等总头: python pm/pm.py accept {t['id']}")
    if reqs:
        print(f"     在途 shim 请求 {len(reqs)} 个: {', '.join(reqs[:6])}")


def cmd_verify(a):
    b = load_board()
    t = task_by_id(b, a.id)
    rc, out = run_verify(t)
    print(f"== verify {t['id']} rc={rc} ==")
    print(out[-4000:])
    save_log(t["id"], out)
    raise SystemExit(0 if rc == 0 else 1)


def cmd_accept(a):
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "review":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}，只有 review 才能验收（先 submit）。")
    # 验收时重跑一次 verify，防止提交后又改坏
    rc, out = run_verify(t)
    if rc != 0 and not a.force:
        save_log(t["id"] + "_acceptfail", out)
        print(f"[x] 验收重跑自检失败 rc={rc}；--force 可强行通过")
        print(out[-2000:])
        raise SystemExit(1)
    t["state"] = "done"
    t["closed_at"] = _now()
    if a.force:
        t["notes"].append(f"{_now()} accept --force")
    save_board(b)
    print(f"[ok] {t['id']} -> done ({t['estimate_days']} 人日)")
    newly = [x for x in b["tasks"] if is_ready(b, x)]
    if newly:
        print("  新解锁: " + ", ".join(f"{x['id']}({x['wave']})" for x in newly))


def cmd_reject(a):
    b = load_board()
    t = task_by_id(b, a.id)
    if t["state"] != "review":
        raise SystemExit(f"[!] {t['id']} 状态是 {t['state']}，只有 review 才能打回。")
    t["state"] = "claimed"
    t["notes"].append(f"{_now()} reject: {a.note or '(未写原因)'}")
    save_board(b)
    print(f"[ok] {t['id']} -> claimed 打回。备注已记录。")


def cmd_block(a):
    b = load_board()
    t = task_by_id(b, a.id)
    t["blocked"] = {"reason": a.reason, "at": _now(), "by": a.by or "lead"}
    save_board(b)
    print(f"[ok] {t['id']} 标记阻塞。")


def cmd_unblock(a):
    b = load_board()
    t = task_by_id(b, a.id)
    t["blocked"] = None
    save_board(b)
    print(f"[ok] {t['id']} 解除阻塞。")


def cmd_gate(a):
    """里程碑闸门：重跑所有 review 任务的自检 + 只读检查 + 全量回归（若已有 run_tests.py）。"""
    b = load_board()
    own = load_ownership()
    fails = []
    rev = [t for t in b["tasks"] if t["state"] == "review"]
    print(f"== gate: {len(rev)} 个 review 任务 ==")
    for t in rev:
        rc, out = run_verify(t)
        mark = "PASS" if rc == 0 else f"FAIL rc={rc}"
        print(f"  {t['id']:<8} {mark}")
        if rc != 0:
            fails.append(t["id"])
            save_log(t["id"] + "_gate", out)
    bad = check_ro(own)
    if bad:
        print("  [x] 只读区: " + "; ".join(bad))
        fails.append("readonly")
    else:
        print("  [ok] 只读区未动")
    # 未被认领的改动
    cur = index_scope(own)
    all_snap = {}
    for p in CLAIMS_DIR.glob("*.json"):
        c = json.loads(p.read_text(encoding="utf-8"))
        all_snap.update(c.get("snapshot", {}))
    unexplained = [k for k, v in cur.items() if k not in all_snap]
    if unexplained:
        print(f"  [i] {len(unexplained)} 个文件在现有快照里没有基线（新任务产出属正常）: {', '.join(unexplained[:6])}")
    rt = ROOT / "pc_client" / "run_tests.py"
    if rt.exists() and a.full:
        p = subprocess.run([sys.executable, str(rt)], cwd=str(ROOT), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        print("  [regression] run_tests.py rc=" + str(p.returncode))
        print((p.stdout or "")[-1500:])
        if p.returncode != 0:
            fails.append("regression")
    if fails:
        print("\n[x] GATE FAIL: " + ", ".join(fails))
        raise SystemExit(1)
    print("\n[ok] GATE PASS")


def cmd_daily(a):
    b = load_board()
    today = _today()
    tasks = b["tasks"]
    by_state = {}
    for t in tasks:
        by_state.setdefault(t["state"], []).append(t)
    done_today = [t for t in tasks if t["state"] == "done" and (t.get("closed_at") or "").startswith(today)]
    review = by_state.get("review", [])
    working = by_state.get("claimed", [])
    ready = [t for t in tasks if is_ready(b, t)]
    blocked = [t for t in tasks if t.get("blocked")]
    done_days = sum(t["estimate_days"] for t in tasks if t["state"] == "done")
    total = sum(t["estimate_days"] for t in tasks)

    L = [f"# 日报 {today}", "",
         f"- 进度: {len(by_state.get('done', []))}/{len(tasks)} 卡完成（{done_days:g}/{total:g} 人日，{done_days / total * 100:.0f}%）",
         f"- 在途(claimed): {len(working)}　待验收(review): {len(review)}　可领取(ready): {len(ready)}　阻塞: {len(blocked)}", ""]
    L += ["## 今日完成", ""] + ([f"- {t['id']} {t['title']}（{t['estimate_days']}g, {t['owner']}）" for t in done_today] or ["- （无）"]) + [""]
    L += ["## 待总头验收", ""] + ([f"- {t['id']} {t['title']} — `python pm/pm.py accept {t['id']}`" for t in review] or ["- （无）"]) + [""]
    L += ["## 在途", ""] + ([f"- {t['id']} {t['title']} — {t['owner']}（{t['claimed_at']} 起）" for t in working] or ["- （无）"]) + [""]
    L += ["## 阻塞", ""] + ([f"- {t['id']} {t['title']} — {t['blocked']['reason']}（{t['blocked'].get('by')}, {t['blocked']['at']}）" for t in blocked] or ["- （无）"]) + [""]
    L += ["## 可派发（ready）", ""] + ([f"- {t['id']} [{t['wave']}] {t['title']}（{t['estimate_days']}g）" for t in ready] or ["- （无）"]) + [""]
    reqs = sorted(p.name for p in SHIM_DIR.glob("*.lua")) if SHIM_DIR.exists() else []
    pend = []
    for r in reqs:
        if not (PM_DIR / "shim_requests" / r.replace(".lua", ".done")).exists():
            pend.append(r)
    L += ["## 待合并 shim 请求（core 处理）", ""] + ([f"- {r}" for r in pend] or ["- （无）"]) + [""]
    text = "\n".join(L)
    DAILY_DIR.mkdir(exist_ok=True)
    (DAILY_DIR / f"{today}.md").write_text(text, encoding="utf-8")
    print(text)


def cmd_shims(a):
    reqs = sorted((SHIM_DIR.glob("*.lua"))) if SHIM_DIR.exists() else []
    if not reqs:
        print("（没有 shim 请求）")
        return
    for r in reqs:
        done = (PM_DIR / "shim_requests" / (r.stem + ".done")).exists()
        merged = (PM_DIR / "shim_requests" / (r.stem + ".merged")).exists()
        print(f"  [{'done' if done else 'PENDING':<7}] {r.name}  ({r.stat().st_size} B)")
    print("\n合并后: pm.py shim-done <name>   打回: 删除 .done 在 .lua 末尾注明原因")


def cmd_shim_done(a):
    name = a.name if a.name.endswith(".lua") else a.name + ".lua"
    src = SHIM_DIR / name
    if not src.exists():
        raise SystemExit(f"[!] 没有 {name}")
    (SHIM_DIR / (Path(name).stem + ".done")).write_text(f"merged at {_now()} by {a.by or 'core'}\n", encoding="utf-8")
    print(f"[ok] 标记已合并: {name}")


def cmd_init(a):
    own = load_ownership()
    p = ro_baseline_path()
    if p.exists() and not a.force:
        print("[i] 只读基线已存在；--force 可重建")
        return
    p.unlink(missing_ok=True)
    cur = ensure_ro_baseline(own, quiet=False)
    print("[ok] 只读基线已建立")


# ------------------------------------------------------------------------- main
def main(argv=None):
    _utf8_stdout()
    ap = argparse.ArgumentParser(prog="pm.py", description="fzjh Python 客户端重构 · 项目管理 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="任务板总览").set_defaults(func=cmd_status)
    sub.add_parser("ready", help="列出可立即领取的任务").set_defaults(func=cmd_ready)
    p = sub.add_parser("show", help="看一张任务卡"); p.add_argument("id"); p.set_defaults(func=cmd_show)

    p = sub.add_parser("claim", help="领取任务（todo -> claimed）")
    p.add_argument("id"); p.add_argument("--agent", required=True); p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_claim)

    p = sub.add_parser("submit", help="提交任务（claimed -> review，自动跑 verify + 越界扫描）")
    p.add_argument("id"); p.set_defaults(func=cmd_submit)

    p = sub.add_parser("verify", help="只跑自检命令"); p.add_argument("id"); p.set_defaults(func=cmd_verify)

    p = sub.add_parser("accept", help="总头验收（review -> done）")
    p.add_argument("id"); p.add_argument("--force", action="store_true"); p.set_defaults(func=cmd_accept)

    p = sub.add_parser("reject", help="总头打回（review -> claimed）")
    p.add_argument("id"); p.add_argument("--note", default=""); p.set_defaults(func=cmd_reject)

    p = sub.add_parser("block", help="标记阻塞"); p.add_argument("id"); p.add_argument("--reason", required=True)
    p.add_argument("--by", default="lead"); p.set_defaults(func=cmd_block)
    p = sub.add_parser("unblock", help="解除阻塞"); p.add_argument("id"); p.set_defaults(func=cmd_unblock)

    p = sub.add_parser("gate", help="里程碑闸门：review 全量重验 + 只读检查 + 回归")
    p.add_argument("--full", action="store_true"); p.set_defaults(func=cmd_gate)

    sub.add_parser("daily", help="生成今日日报 pm/daily/<date>.md").set_defaults(func=cmd_daily)
    sub.add_parser("shims", help="待合并 shim 请求列表").set_defaults(func=cmd_shims)
    p = sub.add_parser("shim-done", help="标记 shim 请求已合并"); p.add_argument("name"); p.add_argument("--by", default="core")
    p.set_defaults(func=cmd_shim_done)
    p = sub.add_parser("init", help="建立/重建只读区基线"); p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
