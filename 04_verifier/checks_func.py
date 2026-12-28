#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交互断言（F*）——方向键、版本切换、重开、场景加载、读数。"""


def run(pg, app, spec, oracle):
    res = []

    # F1 方向键移动（ArrowRight → (3,5)，ArrowDown → (3,6)）
    pg.ev("Lab.setVersion('v0.1.0'); Lab.newGame('v0.1.0')")
    pg.page.keyboard.press("ArrowRight")
    s1 = pg.ev("Lab.state()")
    pg.page.keyboard.press("ArrowDown")
    s2 = pg.ev("Lab.state()")
    ok1 = s1["turn"] == 1 and s1["player"] == [3, 5] and s2["turn"] == 2 and s2["player"] == [3, 6]
    res.append(("F1_arrow_keys_move", ok1, "t=%s p=%s -> t=%s p=%s" % (s1["turn"], s1["player"], s2["turn"], s2["player"])))

    # F2 版本下拉：3 个选项，切到 v0.2.0 后 turnLimit=24
    opts = pg.ev("(() => { const s = document.getElementById('version'); return [s.options.length, s.value]; })()")
    pg.ev("(() => { const s = document.getElementById('version'); s.value = 'v0.2.0'; s.dispatchEvent(new Event('change', {bubbles:true})); })()")
    st = pg.ev("Lab.state()")
    ok2 = opts[0] == 3 and pg.ev("Lab.getVersion()") == "v0.2.0" and st["turnLimit"] == 24
    res.append(("F2_version_select", ok2, "opts=%s ver=%s limit=%s" % (opts[0], pg.ev("Lab.getVersion()"), st["turnLimit"])))

    # F3 重开按钮
    pg.ev("Lab.step('U')")
    pg.ev("document.getElementById('reset').click()")
    ok3 = pg.ev("Lab.state()")["turn"] == 0
    res.append(("F3_reset_button", ok3, "turn=%s" % pg.ev("Lab.state()")["turn"]))

    # F4 R 键重开
    pg.ev("Lab.step('U'); Lab.step('R')")
    pg.page.keyboard.press("r")
    ok4 = pg.ev("Lab.state()")["turn"] == 0
    res.append(("F4_key_r_reset", ok4, "turn=%s" % pg.ev("Lab.state()")["turn"]))

    # F5 loadScene('s2')：回合 9、得分 2、哈希等于期望终态
    pg.ev("Lab.loadScene('s2')")
    st = pg.ev("Lab.state()")
    want = oracle["trajectories"]["s2"]["final"]
    ok5 = st["turn"] == 9 and st["score"] == 2 and st["hash"] == want["hash"] and pg.ev("Lab.getScene()") == "s2"
    res.append(("F5_load_scene", ok5, "turn=%s score=%s hash=%s" % (st["turn"], st["score"], st["hash"])))

    # F6 读数文本含版本/回合/得分/状态
    ro = pg.ev("document.getElementById('readout').textContent")
    ok6 = ("v0.2.0" in ro) and ("9/24" in ro) and ("得分 2" in ro)
    res.append(("F6_readout_text", ok6, ro))

    # F7 非法场景/版本被拒
    r = pg.ev("(() => { const a = Lab.loadScene('nope'); const b = Lab.setVersion('v9.9.9'); return [a, b]; })()")
    res.append(("F7_invalid_scene_version_rejected", r == [False, False], str(r)))

    # F8 控制台干净
    res.append(("F8_console_clean", len(pg.errors) == 0, str(pg.errors[:2])))
    return res
