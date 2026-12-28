#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rubric.json → RUBRIC.md（单源渲染，--check 时只核对是否最新）。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def render(r):
    out = ["# 验收 rubric（%s）" % r["title"], "",
           "> 由 `rubric.json` 渲染，改分项只改 json 再重跑 `python3 render_rubric.py`。", "",
           "计分：%s；共 %d 项。" % (r["scoring"]["scale"], r["scoring"]["total_items"]), ""]
    for g in r["groups"]:
        out += ["## %s · %s" % (g["id"], g["name"]), "", "为什么考这一组：%s" % g["why"], "",
                "| 项 | 达标条件（是/否） | 判定依据 |", "|:--|:--|:--|"]
        for it in g["items"]:
            out.append("| %s | %s | %s |" % (it["id"], it["statement"].replace("|", "\\|"), it["pass_if"]))
        out.append("")
    out += ["## 关键项（任一不过 = 整题不过）", "", ", ".join(r["critical"]), ""]
    return "\n".join(out)


def main():
    r = json.load(open(os.path.join(HERE, "rubric.json"), encoding="utf-8"))
    md = render(r)
    p = os.path.join(HERE, "RUBRIC.md")
    if "--check" in sys.argv:
        cur = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        print("RUBRIC: %s" % ("OK" if cur == md else "STALE"))
        sys.exit(0 if cur == md else 1)
    open(p, "w", encoding="utf-8").write(md)
    n = sum(len(g["items"]) for g in r["groups"])
    assert n == r["scoring"]["total_items"], "total_items=%d 与实际 %d 不符" % (r["scoring"]["total_items"], n)
    print("WROTE", p, "items=%d" % n)


if __name__ == "__main__":
    main()
