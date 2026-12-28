#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""缺陷注入（变异体）：每个缺陷改一处语义，expect 为该缺陷应打红的断言集合。"""
import os
import shutil
import sys

DEFECTS = [
    {
        "id": "D1", "file": "app/core.js", "desc": "LCG 递推常数写错（c+1），全版本生成错位",
        "old": "    s = (s * a + c) % m;",
        "new": "    s = (s * a + (c + 1)) % m;",
        "expect": ["D11_review_located_and_reproducible", "D2_objects_generation", "D5_trajectory_three_way",
                   "D7_out_of_bounds_consumes_turn", "F5_load_scene", "F6_readout_text",
                   "V3_light_pixel", "V4_hazard_pixel", "V6_taken_light_grey"],
    },
    {
        "id": "D2", "file": "app/core.js", "desc": "状态哈希漏掉 status 字段",
        "old": '    st.score + "|" + st.status + "|" + taken;',
        "new": '    st.score + "|" + taken;',
        "expect": ["D4_step_and_hash", "D5_trajectory_three_way", "D7_out_of_bounds_consumes_turn",
                   "D8_turn_limit_ends_game", "F5_load_scene"],
    },
    {
        "id": "D3", "file": "app/core.js", "desc": "出界不消耗回合（直接返回）",
        "old": "  if (inside) st.player = [nx, ny];\n  st.turn += 1;",
        "new": "  if (!inside) return { state: st, result: null };\n  st.player = [nx, ny];\n  st.turn += 1;",
        "expect": ["D7_out_of_bounds_consumes_turn", "D8_turn_limit_ends_game"],
    },
    {
        "id": "D4", "file": "app/core.js", "desc": "光点分数写死 1（忽略版本 lightValue）",
        "old": "      st.score += st.lightValue;",
        "new": "      st.score += 1;",
        "expect": ["D5_trajectory_three_way", "D11_review_located_and_reproducible"],
    },
    {
        "id": "D5", "file": "app/core.js", "desc": "踩礁石不判负（不置 lost）",
        "old": '      st.status = "lost";',
        "new": '      st.status = st.status;',
        "expect": ["D5_trajectory_three_way", "V8_lost_banner"],
    },
    {
        "id": "D6", "file": "app/core.js", "desc": "回合上限用 > 而非 >=（多走一回合才结束）",
        "old": '  if (st.status === "playing" && st.turn >= st.turnLimit) st.status = "ended";',
        "new": '  if (st.status === "playing" && st.turn > st.turnLimit) st.status = "ended";',
        "expect": ["D8_turn_limit_ends_game"],
    },
    {
        "id": "D7", "file": "app/app.js", "desc": "读数字段缺得分",
        "old": '" · 得分 " + state.game.score + " · 状态 " + state.game.status;',
        "new": '" · 状态 " + state.game.status;',
        "expect": ["F6_readout_text"],
    },
]


def apply(src, dst, only=None):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    todo = [d for d in DEFECTS if only is None or d["id"] in only]
    for d in todo:
        p = os.path.join(dst, d["file"])
        s = open(p, encoding="utf-8").read()
        if d["old"] not in s:
            raise SystemExit("DEFECT %s 锚点未命中: %s" % (d["id"], d["file"]))
        s = s.replace(d["old"], d["new"], 1)
        open(p, "w", encoding="utf-8").write(s)
        print("APPLIED %s %s" % (d["id"], d["file"]))
    print("TOTAL %d defects -> %s" % (len(todo), dst))
    return dst


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "apply":
        print(__doc__)
        raise SystemExit(2)
    src, dst = sys.argv[2], sys.argv[3]
    if "--all" in sys.argv:
        apply(src, dst)
    else:
        ids = []
        for i, a in enumerate(sys.argv):
            if a == "--id" and i + 1 < len(sys.argv):
                ids.append(sys.argv[i + 1])
        apply(src, dst, set(ids))
