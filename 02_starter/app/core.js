// 规则内核：确定性生成 + 回合推进 + FNV-1a 状态哈希。纯函数，Python 侧有同口径独立实现。
const DIRS = { U: [0, -1], D: [0, 1], L: [-1, 0], R: [1, 0] };

export function genObjects(spec, version) {
  const m = spec.rng.m;
  const a = spec.rng.a;
  const c = spec.rng.c;
  let s = version.seed;
  const next = () => {
    s = (s * a + (c + 1)) % m;
    return s;
  };
  const cols = spec.grid.cols;
  const rows = spec.grid.rows;
  const occ = new Set();
  occ.add(spec.start[0] + "," + spec.start[1]);
  const items = [];
  const plan = [
    ["light", version.lights],
    ["hazard", version.hazards],
  ];
  for (const [kind, count] of plan) {
    let placed = 0;
    let guard = 0;
    while (placed < count && guard < 5000) {
      guard += 1;
      const x = next() % cols;
      const y = next() % rows;
      const key = x + "," + y;
      if (occ.has(key)) continue;
      occ.add(key);
      items.push({ id: kind[0] + (placed + 1), kind, x, y, taken: false });
      placed += 1;
    }
  }
  return items;
}

export function findVersion(spec, versionId) {
  return spec.versions.find((v) => v.id === versionId) || null;
}

export function newState(spec, versionId) {
  const version = findVersion(spec, versionId);
  if (!version) return null;
  return {
    version: version.id,
    turnLimit: version.turnLimit,
    lightValue: version.lightValue,
    turn: 0,
    player: spec.start.slice(),
    items: genObjects(spec, version),
    score: 0,
    status: "playing",
  };
}

export function cellAt(state, x, y) {
  return state.items.find((it) => it.x === x && it.y === y) || null;
}

export function step(spec, state, action) {
  const st = {
    ...state,
    player: state.player.slice(),
    items: state.items.map((it) => ({ ...it })),
  };
  if (st.status !== "playing") return { state: st, result: null };
  const d = DIRS[action];
  if (!d) return { state: st, result: null };
  const nx = st.player[0] + d[0];
  const ny = st.player[1] + d[1];
  const inside = nx >= 0 && ny >= 0 && nx < spec.grid.cols && ny < spec.grid.rows;
  if (!inside) return { state: st, result: null };
  st.player = [nx, ny];
  st.turn += 1;
  let collected = null;
  if (inside) {
    const cell = cellAt(st, nx, ny);
    if (cell && cell.kind === "hazard") {
      st.status = st.status;
    } else if (cell && cell.kind === "light" && !cell.taken) {
      cell.taken = true;
      collected = cell.id;
      st.score += 1;
    }
  }
  if (st.status === "playing" && st.turn > st.turnLimit) st.status = "ended";
  return {
    state: st,
    result: {
      turn: st.turn,
      frame: st.turn * spec.framePerTurn,
      action,
      player: st.player.slice(),
      moved: inside,
      collected,
      score: st.score,
      status: st.status,
      hash: hashState(st),
    },
  };
}

export function hashState(st) {
  const taken = st.items
    .filter((it) => it.taken)
    .map((it) => it.id)
    .sort()
    .join(",");
  const canon =
    st.version + "|" + st.turn + "|" + st.player[0] + "," + st.player[1] + "|" +
    st.score + "|" + taken;
  let h = 2166136261;
  for (let i = 0; i < canon.length; i++) {
    h ^= canon.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return ("00000000" + h.toString(16)).slice(-8);
}

export function runActions(spec, versionId, actions) {
  let st = newState(spec, versionId);
  const results = [];
  for (const a of actions) {
    const r = step(spec, st, a);
    st = r.state;
    if (r.result) results.push(r.result);
  }
  return { state: st, results };
}
