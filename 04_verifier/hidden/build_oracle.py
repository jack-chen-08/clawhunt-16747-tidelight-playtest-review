#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由真源 02_input/spec/params.json 独立现推隐藏期望（Python 独立实现生成+回合推进+FNV-1a），
同时落盘 3 份游玩轨迹（画面/操作/结果 三要素对齐）。

    python3 04_verifier/hidden/build_oracle.py
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(os.path.dirname(HERE))
SPEC_PATH = os.path.join(PKG, "02_input", "spec", "params.json")
OUT = os.path.join(HERE, "oracle_expectations.json")
TRAJ_DIR = os.path.join(PKG, "03_reference", "trajectories")
DIRS = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}


def canonical(obj):
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def gen_objects(spec, ver):
    m, a, c = spec["rng"]["m"], spec["rng"]["a"], spec["rng"]["c"]
    s = [ver["seed"]]

    def nxt():
        s[0] = (s[0] * a + c) % m
        return s[0]

    cols, rows = spec["grid"]["cols"], spec["grid"]["rows"]
    occ = {tuple(spec["start"])}
    items = []
    for kind, count in (("light", ver["lights"]), ("hazard", ver["hazards"])):
        placed = 0
        guard = 0
        while placed < count and guard < 5000:
            guard += 1
            x = nxt() % cols
            y = nxt() % rows
            if (x, y) in occ:
                continue
            occ.add((x, y))
            items.append({"id": kind[0] + str(placed + 1), "kind": kind, "x": x, "y": y, "taken": False})
            placed += 1
    return items


def hash_state(st):
    taken = ",".join(sorted(it["id"] for it in st["items"] if it["taken"]))
    canon = "%s|%d|%d,%d|%d|%s|%s" % (
        st["version"], st["turn"], st["player"][0], st["player"][1], st["score"], st["status"], taken
    )
    h = 2166136261
    for ch in canon.encode("utf-8"):
        h ^= ch
        h = (h * 16777619) & 0xFFFFFFFF
    return "%08x" % h


def new_state(spec, ver):
    return {
        "version": ver["id"],
        "turnLimit": ver["turnLimit"],
        "lightValue": ver["lightValue"],
        "turn": 0,
        "player": list(spec["start"]),
        "items": gen_objects(spec, ver),
        "score": 0,
        "status": "playing",
    }


def step(spec, st, action):
    st = {
        "version": st["version"],
        "turnLimit": st["turnLimit"],
        "lightValue": st["lightValue"],
        "turn": st["turn"],
        "player": list(st["player"]),
        "items": [dict(it) for it in st["items"]],
        "score": st["score"],
        "status": st["status"],
    }
    if st["status"] != "playing":
        return st, None
    d = DIRS.get(action)
    if not d:
        return st, None
    nx, ny = st["player"][0] + d[0], st["player"][1] + d[1]
    inside = 0 <= nx < spec["grid"]["cols"] and 0 <= ny < spec["grid"]["rows"]
    if inside:
        st["player"] = [nx, ny]
    st["turn"] += 1
    collected = None
    if inside:
        cell = next((it for it in st["items"] if it["x"] == nx and it["y"] == ny), None)
        if cell and cell["kind"] == "hazard":
            st["status"] = "lost"
        elif cell and cell["kind"] == "light" and not cell["taken"]:
            cell["taken"] = True
            collected = cell["id"]
            st["score"] += st["lightValue"]
    if st["status"] == "playing" and st["turn"] >= st["turnLimit"]:
        st["status"] = "ended"
    return st, {
        "turn": st["turn"],
        "frame": st["turn"] * spec["framePerTurn"],
        "action": action,
        "player": list(st["player"]),
        "moved": inside,
        "collected": collected,
        "score": st["score"],
        "status": st["status"],
        "hash": hash_state(st),
    }


def run_actions(spec, ver, actions):
    st = new_state(spec, ver)
    results = []
    for a in actions:
        st, r = step(spec, st, a)
        if r:
            results.append(r)
    return st, results


def cell_center(spec, x, y):
    g = spec["grid"]
    return [g["ox"] + x * g["cell"] + g["cell"] // 2, g["oy"] + y * g["cell"] + g["cell"] // 2]


def main():
    spec = json.load(open(SPEC_PATH, encoding="utf-8"))
    vmap = {v["id"]: v for v in spec["versions"]}
    os.makedirs(TRAJ_DIR, exist_ok=True)

    trajs = {}
    for sc in spec["scenes"]:
        ver = vmap[sc["version"]]
        st, results = run_actions(spec, ver, sc["actions"])
        traj = {
            "scene": sc["id"],
            "sceneName": sc["name"],
            "version": sc["version"],
            "seed": spec["rng"]["seed"],
            "framePerTurn": spec["framePerTurn"],
            "steps": results,
            "final": {"hash": hash_state(st), "score": st["score"], "status": st["status"], "turn": st["turn"]},
        }
        trajs[sc["id"]] = traj
        json.dump(traj, open(os.path.join(TRAJ_DIR, sc["id"] + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    # 首帧位置探针（每个版本开局第 1 个光点 / 礁石 / 玩家）
    probes = []
    for v in spec["versions"]:
        st = new_state(spec, v)
        light = next(it for it in st["items"] if it["kind"] == "light")
        haz = next(it for it in st["items"] if it["kind"] == "hazard")
        probes.append({"version": v["id"], "kind": "player", "xy": cell_center(spec, *spec["start"])})
        probes.append({"version": v["id"], "kind": "light", "cell": [light["x"], light["y"]],
                       "xy": cell_center(spec, light["x"], light["y"]), "id": light["id"]})
        probes.append({"version": v["id"], "kind": "hazard", "cell": [haz["x"], haz["y"]],
                       "xy": cell_center(spec, haz["x"], haz["y"]), "id": haz["id"]})

    out = {
        "specSha256": canonical(spec),
        "versions": {v["id"]: {"turnLimit": v["turnLimit"], "lights": v["lights"], "hazards": v["hazards"],
                               "lightValue": v["lightValue"], "seed": v["seed"]} for v in spec["versions"]},
        "scenes": {sc["id"]: {"version": sc["version"], "actions": sc["actions"]} for sc in spec["scenes"]},
        "trajectories": trajs,
        "objects": {v["id"]: new_state(spec, v)["items"] for v in spec["versions"]},
        "probes": probes,
        "framePerTurn": spec["framePerTurn"],
    }

    # 额外口径：出界/回合上限/连步/进度条宽度
    v1 = vmap["v0.1.0"]
    st_oob, res_oob = run_actions(spec, v1, ["L", "L", "L"])
    st_lim, res_lim = run_actions(spec, v1, ["U"] * 20)
    st_two, res_two = run_actions(spec, v1, ["R"])
    out["extra"] = {
        "oob": {"results": res_oob, "final": {"player": st_oob["player"], "turn": st_oob["turn"],
                                              "hash": hash_state(st_oob)}},
        "limit20": {"steps": len(res_lim), "final": {"turn": st_lim["turn"], "status": st_lim["status"],
                                                    "hash": hash_state(st_lim)},
                    "last": res_lim[-1]},
        "after_R_v010": {"result": res_two[-1], "hash": hash_state(st_two)},
        "bar_width_at_turn": {"8": round(480 * 8 / v1["turnLimit"]), "20": 480},
        "s1_turn2_taken": ["l4"],
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ORACLE WRITTEN sha=%s" % out["specSha256"][:12])
    for sid, t in trajs.items():
        print(sid, t["version"], "steps=%d" % len(t["steps"]), "final=", t["final"])
        print("  ", [(s["action"], tuple(s["player"]), s["collected"], s["score"], s["status"]) for s in t["steps"]])


if __name__ == "__main__":
    main()
