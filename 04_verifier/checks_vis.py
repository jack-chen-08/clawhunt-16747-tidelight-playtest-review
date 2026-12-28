#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视觉断言（V*）——canvas 像素均值探针；不比对整图哈希。"""
import verify_lib as VL


def mean_at(pg, xy, r=2):
    px = VL.pixels(pg, "#stage", xy[0], xy[1], r)
    n = len(px) or 1
    return (sum(p[0] for p in px) / n, sum(p[1] for p in px) / n, sum(p[2] for p in px) / n)


def is_col(pg, xy, rgb, tol=10):
    got = mean_at(pg, xy)
    return all(abs(got[i] - rgb[i]) <= tol for i in range(3)), got


def center(spec, x, y):
    g = spec["grid"]
    return [g["ox"] + x * g["cell"] + g["cell"] // 2, g["oy"] + y * g["cell"] + g["cell"] // 2]


def run(pg, app, spec, oracle):
    res = []
    P = {k: VL.hex2rgb(v) for k, v in spec["palette"].items()}

    # V1 画布几何 + 底色
    g = pg.ev("(() => { const c = document.getElementById('stage'); return [c.width, c.height, c.getAttribute('width'), c.getAttribute('height')]; })()")
    ok_bg, c00 = is_col(pg, [5, 5], P["bg"], tol=4)
    res.append(("V1_canvas_geometry_bg", g == [800, 480, "800", "480"] and ok_bg, "geom=%s corner=%s" % (g, c00)))

    # V2 开局守灯人在起点格
    pg.ev("Lab.setVersion('v0.1.0'); Lab.newGame('v0.1.0')")
    ok2, got2 = is_col(pg, center(spec, *spec["start"]), P["player"])
    res.append(("V2_player_at_start", ok2, "got=%s" % (got2,)))

    # V3 光点像素（v0.1.0 首枚 l1）
    pr = [p for p in oracle["probes"] if p["version"] == "v0.1.0"]
    light = [p for p in pr if p["kind"] == "light"][0]
    ok3, got3 = is_col(pg, light["xy"], P["light"])
    res.append(("V3_light_pixel", ok3, "xy=%s got=%s" % (light["xy"], got3)))

    # V4 礁石像素
    haz = [p for p in pr if p["kind"] == "hazard"][0]
    ok4, got4 = is_col(pg, haz["xy"], P["hazard"])
    res.append(("V4_hazard_pixel", ok4, "xy=%s got=%s" % (haz["xy"], got4)))

    # V5 移动后：新格有守灯人，旧格不再是守灯人
    pg.ev("Lab.step('R')")
    ok_new, got_new = is_col(pg, center(spec, 3, 5), P["player"])
    ok_old, got_old = is_col(pg, center(spec, 2, 5), P["player"], tol=10)
    res.append(("V5_move_repaints_player", ok_new and not ok_old, "new=%s old=%s" % (ok_new, ok_old)))

    # V6 已取光点变灰（s1 第 2 回合吃到 l4=(3,4)）
    pg.ev("Lab.loadScene('s1')")
    ok6, got6 = is_col(pg, center(spec, 3, 4), P["lightDone"])
    res.append(("V6_taken_light_grey", ok6, "got=%s want=%s" % (got6, P["lightDone"])))

    # V7 回合进度条：turn0 无条；s1 第 8 回合宽 192 且条外是底
    pg.ev("Lab.newGame('v0.1.0')")
    ok_bar0, got_bar0 = is_col(pg, [44, 427], P["bg"])
    pg.ev("Lab.loadScene('s1')")
    ok_bar, got_bar = is_col(pg, [44, 427], P["bar"])
    ok_beyond, got_beyond = is_col(pg, [40 + 192 + 12, 427], P["bg"])
    res.append(("V7_turn_progress_bar", ok_bar0 and ok_bar and ok_beyond,
                "t0=%s bar=%s beyond=%s" % (ok_bar0, ok_bar, ok_beyond)))

    # V8 失败横幅（s3 撞礁）→ lost 色；重开后回底
    pg.ev("Lab.loadScene('s3')")
    ok8a, got8a = is_col(pg, [280, 32], P["lost"])
    pg.ev("Lab.newGame('v0.3.0')")
    ok8b, got8b = is_col(pg, [280, 32], P["bg"])
    res.append(("V8_lost_banner", ok8a and ok8b, "lost=%s after_reset=%s" % (ok8a, ok8b)))

    # V9 右侧面板与面板外留白
    ok9a, _ = is_col(pg, [600, 200], P["panel"])
    ok9b, _ = is_col(pg, [600, 420], P["bg"])
    res.append(("V9_panel_rect", ok9a and ok9b, "panel=%s below=%s" % (ok9a, ok9b)))

    return res
