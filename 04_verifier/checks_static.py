#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""静态与真源断言（S*/Q1/G*）——不起浏览器。"""
import hashlib
import json
import os
import re
import subprocess

NET_PATTERNS = [r"https?://", r"\bfetch\s*\(", r"XMLHttpRequest", r"WebSocket", r"\bimport\s*\(",
                r"EventSource", r"navigator\.sendBeacon"]
OTHER_ORDERS = ["10724", "12285", "13474", "12284", "19240", "16754", "11874", "14389"]


def read(path):
    try:
        return open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""


def app_sources(app):
    out = {}
    for dirpath, _dirs, files in os.walk(app):
        for f in files:
            if f.endswith((".js", ".html", ".css")) and "spec.js" not in f:
                p = os.path.join(dirpath, f)
                out[os.path.relpath(p, app)] = read(p)
    return out


def run(app, pkg, spec, oracle):
    res = []
    srcs = app_sources(app)
    blob = "\n".join(srcs.values())

    hits = [p for p in NET_PATTERNS if re.search(p, blob)]
    res.append(("S1_no_network", not hits, "无外链/网络调用" if not hits else "命中: %s" % hits))

    bs = os.path.join(pkg, "03_reference", "scripts", "build_spec.py")
    if not os.path.exists(bs):
        bs = os.path.join(app, "scripts", "build_spec.py")
    if not os.path.exists(bs):
        res.append(("S2_spec_check", False, "缺 scripts/build_spec.py"))
    else:
        env = dict(os.environ, HERMES_SPEC_JSON=os.path.join(pkg, "02_input", "spec", "params.json"))
        r = subprocess.run(["python3", bs, "--check"], capture_output=True, text=True, timeout=60, env=env)
        res.append(("S2_spec_check", r.returncode == 0, (r.stdout or r.stderr).strip()[:200]))

    others = [o for o in OTHER_ORDERS if re.search(r"\b%s\b" % o, blob)]
    res.append(("S3_no_other_order_ids", not others, "无他单号" if not others else "命中: %s" % others))

    html = read(os.path.join(app, "index.html"))
    refs = re.findall(r'(?:src|href)\s*=\s*"([^"]+)"', html)
    bad = [r for r in refs if not r.startswith("data:") and (r.startswith(("http", "//", "/"))
                                                         or not os.path.exists(os.path.join(app, r.lstrip("./"))))]
    mods = []
    for name, txt in srcs.items():
        if name.endswith(".js"):
            mods += re.findall(r'from\s+"([^"]+)"', txt) + re.findall(r"from\s+'([^']+)'", txt)
    badmod = [m for m in mods if not m.startswith("./")]
    dep_ok = (not bad) and (not badmod) and len([r for r in refs if r.endswith(".css")]) >= 1
    res.append(("S4_local_deps_only", dep_ok,
                "html 引用 %d 条本地文件, js import %d 条本地模块%s" % (len(refs), len(mods),
                "" if dep_ok else " | bad=%s badmod=%s" % (bad[:3], badmod[:3]))))

    canon = json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sha = hashlib.sha256(canon.encode()).hexdigest()
    specjs = read(os.path.join(app, "app", "spec.js"))
    m = re.search(r'SPEC_SHA256\s*=\s*"([0-9a-f]{64})"', specjs)
    ok = (sha == oracle["specSha256"]) and bool(m) and m.group(1) == sha
    res.append(("Q1_spec_frozen", ok, "specSha256=%s app=%s" % (sha[:12], m.group(1)[:12] if m else "NA")))

    lic_dir = os.path.join(pkg, "05_license")
    lic = [f for f in os.listdir(lic_dir) if f.endswith((".md", ".txt"))] if os.path.isdir(lic_dir) else []
    lic_txt = "\n".join(read(os.path.join(lic_dir, f)) for f in lic)
    res.append(("G1_license_present", len(lic) >= 2 and "授权" in lic_txt,
                "05_license 文件 %s" % lic))

    req_dir = os.path.join(pkg, "01_requirement")
    reqs = os.listdir(req_dir) if os.path.isdir(req_dir) else []
    has_req = any("原始需求" in f for f in reqs) and any("演进" in f for f in reqs)
    rub = os.path.exists(os.path.join(pkg, "04_rubric", "rubric.json"))
    res.append(("G2_four_parts_present", has_req and rub, "requirement=%s rubric.json=%s" % (reqs, rub)))

    todos = [n for n, t in srcs.items() if re.search(r"TODO|FIXME|待实现", t)]
    res.append(("G3_no_todo_markers", not todos, "无 TODO/FIXME" if not todos else "命中: %s" % todos))
    return res
