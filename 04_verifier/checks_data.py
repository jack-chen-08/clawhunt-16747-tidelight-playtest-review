#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据/口径断言（D*）——版本、生成、轨迹三要素、评审定位。"""
import json
import os


def read_json(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def pkg_of(app):
    cur = os.path.abspath(app)
    while cur != os.path.dirname(cur):
        if os.path.exists(os.path.join(cur, "02_input", "spec", "params.json")):
            return cur
        cur = os.path.dirname(cur)
    return os.environ.get("VERIFY_PKG") or os.path.dirname(os.path.dirname(os.path.abspath(app)))


def run(pg, app, spec, oracle):
    res = []
    pkg = pkg_of(app)

    # D1 版本清单
    vs = pg.ev("Lab.versions()")
    want = oracle["versions"]
    ok1 = len(vs) == len(want) and all(
        v["id"] in want and all(v[k] == want[v["id"]][k] for k in ("turnLimit", "lights", "hazards", "lightValue", "seed"))
        for v in vs
    )
    res.append(("D1_versions_catalog", ok1, "%d 版本 %s" % (len(vs), [v["id"] for v in vs])))

    # D2 各版本开局生成指纹（LCG 逐格一致）
    bad = []
    for vid, items in oracle["objects"].items():
        pg.ev("Lab.setVersion(%r)" % vid)
        got = pg.ev("Lab.state()")["items"]
        g = [(it["id"], it["kind"], it["x"], it["y"], it["taken"]) for it in got]
        w = [(it["id"], it["kind"], it["x"], it["y"], it["taken"]) for it in items]
        if g != w:
            bad.append(vid)
    res.append(("D2_objects_generation", not bad, "不一致版本 %s" % bad if bad else "3 版本逐格一致"))

    # D3 开局态
    pg.ev("Lab.setVersion('v0.1.0')")
    pg.ev("Lab.newGame('v0.1.0')")
    st = pg.ev("Lab.state()")
    ok3 = st["turn"] == 0 and st["player"] == spec["start"] and st["score"] == 0 and st["status"] == "playing"
    res.append(("D3_start_state", ok3, "turn=%s player=%s score=%s" % (st["turn"], st["player"], st["score"])))

    # D4 单步语义与状态哈希
    got = pg.ev("Lab.step('R')")
    want_r = oracle["extra"]["after_R_v010"]["result"]
    ok4 = got is not None and got["hash"] == want_r["hash"] and got["player"] == want_r["player"] and got["frame"] == want_r["frame"]
    res.append(("D4_step_and_hash", ok4, "hash=%s 期望 %s" % (got and got["hash"], want_r["hash"])))

    # D5 轨迹三要素：磁盘文件 == 隐藏期望 == Lab.trajectory
    bad = []
    for sid in ("s1", "s2", "s3"):
        disk = read_json(os.path.join(pkg, "03_reference", "trajectories", sid + ".json"))
        want_t = oracle["trajectories"][sid]
        lab_t = pg.ev("Lab.trajectory(%r)" % sid)
        if disk != want_t:
            bad.append(sid + ":disk")
        elif lab_t != want_t:
            bad.append(sid + ":lab")
    res.append(("D5_trajectory_three_way", not bad, "偏差 %s" % bad if bad else "3 份 × 磁盘/期望/Lab 一致"))

    # D6 轨迹三要素自洽（frame=turn*12, turn 递增, final.hash=末步 hash）
    bad = []
    for sid, t in oracle["trajectories"].items():
        for i, s in enumerate(t["steps"]):
            if s["turn"] != i + 1 or s["frame"] != s["turn"] * oracle["framePerTurn"]:
                bad.append("%s#%d" % (sid, i + 1))
        if t["steps"] and t["final"]["hash"] != t["steps"][-1]["hash"]:
            bad.append(sid + ":final")
    res.append(("D6_trajectory_alignment_rules", not bad, "偏差 %s" % bad[:4] if bad else "54 步全部对齐"))

    # D7 出界消耗回合且不移动
    r = pg.ev("(() => { Lab.setVersion('v0.1.0'); Lab.newGame('v0.1.0'); const out = Lab.runActions(['L','L','L']); return [out.finalHash, out.final]; })()")
    ok7 = r[0] == oracle["extra"]["oob"]["final"]["hash"] and r[1] == oracle["extra"]["oob"]["final"]["player"]
    res.append(("D7_out_of_bounds_consumes_turn", ok7, "hash=%s player=%s" % (r[0], r[1])))

    # D8 回合上限 → ended
    r = pg.ev("(() => { Lab.setVersion('v0.1.0'); Lab.newGame('v0.1.0'); const out = Lab.runActions(Array(20).fill('U')); return [out.finalHash, out.results.length, out.results[out.results.length-1].status]; })()")
    lw = oracle["extra"]["limit20"]
    res.append(("D8_turn_limit_ends_game", r[0] == lw["final"]["hash"] and r[2] == lw["final"]["status"] == "ended",
                "hash=%s n=%s last=%s" % (r[0], r[1], r[2])))

    # D9 确定性 & 非法操作
    r = pg.ev("(() => { const a = Lab.runActions(['U','R','D']).finalHash; const b = Lab.runActions(['U','R','D']).finalHash; const c = Lab.runActions(['Q']).results.length; return [a, b, c]; })()")
    ok9 = r[0] == r[1] and r[2] == 0
    res.append(("D9_determinism_and_invalid_action", ok9, str(r)))

    # D10 版本差异（光点数量 6/8/9）
    got = {}
    for vid in ("v0.1.0", "v0.2.0", "v0.3.0"):
        pg.ev("Lab.setVersion(%r)" % vid)
        got[vid] = sum(1 for it in pg.ev("Lab.state()")["items"] if it["kind"] == "light")
    ok10 = got == {k: v["lights"] for k, v in oracle["versions"].items()}
    res.append(("D10_versions_differ", ok10, str(got)))

    # D11 评审定位：version/scene 合法、repro 对齐、observed 可复现且 != expected
    rv = read_json(os.path.join(pkg, "03_reference", "reviews", "review.json"))
    bad = []
    if not rv or not isinstance(rv.get("issues"), list):
        bad.append("review.json 缺失或无 issues")
    else:
        for it in rv["issues"]:
            sc = oracle["scenes"].get(it["scene"])
            if not sc:
                bad.append(it["id"] + ":scene")
                continue
            if it["version"] != sc["version"] and it["version"] not in oracle["versions"]:
                bad.append(it["id"] + ":version")
            # 先按 issue 的版本/序列模拟到 turnTo，验证 repro 就是该场景前 turnTo 步
            eff = {"version": it["version"], "actions": it["repro"]}
            if it["repro"] != sc["actions"][: it["turnTo"]]:
                bad.append(it["id"] + ":repro_prefix")
                continue
            if it["turnTo"] > oracle["versions"][it["version"]]["turnLimit"]:
                bad.append(it["id"] + ":turn_limit")
            # 用页面 Lab 直接复算（Lab.fieldAt 走场景版本）
            chk = it["check"]
            val = pg.ev("Lab.fieldAt(%r, %d, %r)" % (it["scene"], chk["turn"], chk["field"]))
            if val != chk["observed"]:
                bad.append("%s:observed(%s!=%s)" % (it["id"], val, chk["observed"]))
            if chk["expected"] == chk["observed"]:
                bad.append(it["id"] + ":expected_same")
    res.append(("D11_review_located_and_reproducible", not bad, "偏差 %s" % bad[:4] if bad else "5 条评审全部定位可复现"))

    return res
