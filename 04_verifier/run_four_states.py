#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""四态自证：参考解全绿 / 起始态整体红 / 每个变异体恰好目标转红 / 等价实现全绿。

    python3 04_verifier/run_four_states.py [--keep]
输出 evidence/four_states.json + 末行 RESULT: PASS|FAIL
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "mutations"))
sys.path.insert(0, HERE)

import defects  # noqa: E402

VERIFY = os.path.join(HERE, "verify.py")
REF = os.path.join(PKG, "03_reference", "game")
VAR = os.path.join(HERE, "variant")


def run_verify(app_dir, out_json):
    r = subprocess.run([sys.executable, VERIFY, "--app", app_dir, "--json", out_json],
                       capture_output=True, text=True, timeout=900)
    if not os.path.exists(out_json):
        raise SystemExit("verify 没写出 json：\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return json.load(open(out_json, encoding="utf-8"))


def build_variant(alt, graph_file, tmp):
    dst = os.path.join(tmp, alt)
    shutil.copytree(REF, dst)
    shutil.copyfile(os.path.join(VAR, graph_file), os.path.join(dst, "app", "core.js"))
    return dst


def main():
    keep = "--keep" in sys.argv
    tmp = tempfile.mkdtemp(prefix="fourstates16747_")
    states, problems = [], []
    ref = run_verify(REF, os.path.join(tmp, "ref.json"))
    states.append({"state": "reference", "ok": ref["all_ok"], "fail": ref["fail"], "failed_ids": ref["failed_ids"]})
    if not ref["all_ok"]:
        problems.append("reference 未全绿: %s" % ref["failed_ids"])

    st_dir = os.path.join(PKG, "02_starter")
    st = run_verify(st_dir, os.path.join(tmp, "starter.json"))
    need = sorted({i for d in defects.DEFECTS for i in d["expect"]})
    missing = [i for i in need if i not in st["failed_ids"]]
    states.append({"state": "starter", "ok": st["fail"] > 0 and not missing, "fail": st["fail"],
                   "failed_ids": st["failed_ids"], "expect_all_red": need, "missing": missing})
    if missing:
        problems.append("starter 应红的没红: %s" % missing)

    for d in defects.DEFECTS:
        mdir = defects.apply(REF, os.path.join(tmp, "m_" + d["id"]), [d["id"]])
        res = run_verify(mdir, os.path.join(tmp, "m_%s.json" % d["id"]))
        got, exp = sorted(res["failed_ids"]), sorted(d["expect"])
        exact = got == exp
        states.append({"state": "mutant_" + d["id"], "desc": d["desc"], "ok": exact,
                       "failed_ids": got, "expect": exp})
        if not exact:
            problems.append("变异体 %s 失败集不符：得到 %s 期望 %s" % (d["id"], got, exp))

    for alt, f in (("alt_1", "alt_1_core.js"), ("alt_2", "alt_2_core.js")):
        adir = build_variant(alt, f, tmp)
        res = run_verify(adir, os.path.join(tmp, alt + ".json"))
        states.append({"state": alt, "ok": res["all_ok"], "fail": res["fail"], "failed_ids": res["failed_ids"]})
        if not res["all_ok"]:
            problems.append("%s 未全绿: %s" % (alt, res["failed_ids"]))

    out = {"order": "16747", "total_assertions": ref["total"], "states": states, "problems": problems,
           "all_ok": not problems}
    os.makedirs(os.path.join(PKG, "evidence"), exist_ok=True)
    jp = os.path.join(PKG, "evidence", "four_states.json")
    json.dump(out, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in states:
        print("%-12s ok=%-5s fail=%-2s %s" % (s["state"], s["ok"], len(s.get("failed_ids", [])),
                                              s.get("failed_ids", [])))
    print("RESULT:", "PASS" if not problems else "FAIL")
    if problems:
        print("\n".join(" - " + p for p in problems))
    if not keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
