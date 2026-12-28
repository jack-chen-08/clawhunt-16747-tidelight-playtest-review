#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""11874 群岛通勤等时圈地图任务包 —— 判分器（断言式，逐条独立 PASS/FAIL）。

    python3 04_verifier/verify.py                      # 默认判 03_reference
    python3 04_verifier/verify.py --app 02_starter     # 判起始态
    python3 04_verifier/verify.py --app <mutant 目录> --json out.json

末行固定：VERIFY: PASS|FAIL n=<总数> fail=<失败数>
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PKG = os.path.dirname(HERE)
os.environ.setdefault("VERIFY_PKG", PKG)

import checks_static  # noqa: E402
import checks_data  # noqa: E402
import checks_func  # noqa: E402
import checks_vis  # noqa: E402


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", default=os.path.join(PKG, "03_reference", "game"))
    ap.add_argument("--json", default=None)
    ap.add_argument("--skip-ui", action="store_true")
    args = ap.parse_args()

    spec = load_json(os.path.join(PKG, "02_input", "spec", "params.json"))
    oracle = load_json(os.path.join(HERE, "hidden", "oracle_expectations.json"))
    app = os.path.abspath(args.app)

    results = []
    results += checks_static.run(app, PKG, spec, oracle)
    if not args.skip_ui:
        import verify_lib as VL
        pg = VL.Page(app)
        try:
            results += checks_data.run(pg, app, spec, oracle)
            results += checks_func.run(pg, app, spec, oracle)
            results += checks_vis.run(pg, app, spec, oracle)
        finally:
            pg.close()

    fails = [r for r in results if not r[1]]
    for i, (aid, good, detail) in enumerate(results, 1):
        print("%2d %-28s %-4s %s" % (i, aid, "PASS" if good else "FAIL", detail[:150]))
    summary = {"app": app, "total": len(results), "fail": len(fails),
               "failed_ids": [f[0] for f in fails], "all_ok": not fails,
               "results": [{"id": a, "ok": b, "detail": d} for a, b, d in results]}
    print("VERIFY: %s n=%d fail=%d" % ("PASS" if not fails else "FAIL", len(results), len(fails)))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
