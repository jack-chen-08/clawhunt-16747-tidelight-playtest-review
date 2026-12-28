#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""包闸自检：四部分/真源冻结/rubric 断言闭包/文档/证据一致，末行 PACKAGE-SELFCHECK n/n PASS。

    python3 04_verifier/package_gate.py
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
ORDER = os.path.basename(PKG)


def read(p):
    return open(p, encoding="utf-8").read()


def main():
    res = []

    def add(name, ok, note=""):
        res.append((name, bool(ok), note))

    need = ["01_requirement", "02_input", "03_reference", "04_rubric", "04_verifier", "05_license", "docs"]
    add("P1_four_parts", all(os.path.isdir(os.path.join(PKG, d)) for d in need),
        ",".join(d for d in need if not os.path.isdir(os.path.join(PKG, d))) or "齐")

    req = os.listdir(os.path.join(PKG, "01_requirement"))
    has_raw = any("原始需求" in f for f in req)
    has_ac = any("AC" in f for f in req)
    has_evo = any("演进" in f for f in req)
    add("P2_requirement_docs", has_raw and has_ac and has_evo, str(sorted(req)))

    spec = json.load(open(os.path.join(PKG, "02_input", "spec", "params.json"), encoding="utf-8"))
    canon = json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sha = hashlib.sha256(canon.encode()).hexdigest()
    specjs = read(os.path.join(PKG, "03_reference", "game", "app", "spec.js"))
    add("P3_spec_frozen", sha in specjs, "sha=%s" % sha[:12])

    html = read(os.path.join(PKG, "03_reference", "game", "index.html"))
    add("P4_index_no_external", not re.search(r"https?://", html), "无外链")
    add("P5_input_material",
        len(os.listdir(os.path.join(PKG, "02_input"))) >= 2, str(sorted(os.listdir(os.path.join(PKG, "02_input")))))

    rub = json.load(open(os.path.join(PKG, "04_rubric", "rubric.json"), encoding="utf-8"))
    vr = json.load(open(os.path.join(PKG, "evidence", "verify_reference.json"), encoding="utf-8"))
    ids = set(x["id"] for x in vr.get("results", []))
    declared = set()
    for g in rub["groups"]:
        for it in g["items"]:
            declared.update(re.findall(r"[A-Z]\d+_[a-z0-9_]+", it["pass_if"]))
    add("P6_rubric_assertion_closure", declared and declared <= ids,
        "pass_if 引用 %d 条，缺 %s" % (len(declared), sorted(declared - ids) or "无"))
    add("P7_rubric_rendered", os.path.exists(os.path.join(PKG, "04_rubric", "RUBRIC.md")), "")
    add("P8_license", len(os.listdir(os.path.join(PKG, "05_license"))) >= 2, "")
    add("P9_docs", all(os.path.exists(os.path.join(PKG, p)) for p in
                       ["README.md", "CHANGES.md", "ENVIRONMENT.md", "docs/RUN.md", "docs/SOURCES_AND_LICENSES.md"]), "")
    add("P10_verify_reference_green", vr.get("all_ok") is True and vr.get("fail") == 0,
        "n=%s fail=%s" % (vr.get("total"), vr.get("fail")))
    fs = json.load(open(os.path.join(PKG, "evidence", "four_states.json"), encoding="utf-8"))
    add("P11_four_states_green", fs.get("all_ok") is True and not fs.get("problems"), str(fs.get("problems") or "无"))
    st = [s for s in fs["states"] if s["state"] == "starter"]
    add("P12_starter_not_green", bool(st) and len(st[0]["failed_ids"]) > 0,
        "starter 红 %d 条" % (len(st[0]["failed_ids"]) if st else 0))
    alt = [s for s in fs["states"] if s["state"].startswith("alt")]
    add("P13_equivalents_green", alt and all(s["ok"] for s in alt), "alt=%s" % [(s["state"], s["ok"]) for s in alt])

    blob = ""
    for root, _, files in os.walk(os.path.join(PKG, "03_reference")):
        for f in files:
            if f.endswith((".js", ".html", ".css")):
                blob += read(os.path.join(root, f))
    add("P14_no_todo", not re.search(r"TODO|FIXME|XXX", blob), "")
    add("P15_no_other_orders", not any(re.search(r"\b%s\b" % o, blob)
                                       for o in ["13474", "10724", "12285", "12284", "19240", "16754", "14389", "16747"] if o != ORDER), "")

    npass = sum(1 for _, ok, _ in res if ok)
    for i, (name, ok, note) in enumerate(res, 1):
        print("%2d %-32s %s %s" % (i, name, "PASS" if ok else "FAIL", note))
    out = {"order": ORDER, "passed": npass, "total": len(res),
           "results": [{"name": n, "ok": ok, "note": note} for n, ok, note in res]}
    json.dump(out, open(os.path.join(PKG, "evidence", "package_selfcheck.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("PACKAGE-SELFCHECK %d/%d %s" % (npass, len(res), "PASS" if npass == len(res) else "FAIL"))
    return 0 if npass == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
