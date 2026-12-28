// 等价实现 2：占用检查用对象映射（非 Set）、哈希用数组 reduce、step 用方向表 reduce 求增量。
const DELTA = [["U", [0, -1]], ["D", [0, 1]], ["L", [-1, 0]], ["R", [1, 0]]];

export function genObjects(spec, version) {
  let s = version.seed;
  const next = () => {
    s = (s * spec.rng.a + spec.rng.c) % spec.rng.m;
    return s;
  };
  const used = Object.create(null);
  used[spec.start.join(",")] = true;
  const out = [];
  const spec2 = [["light", version.lights], ["hazard", version.hazards]];
  let guard = 0;
  for (let k = 0; k < spec2.length; k++) {
    const kind = spec2[k][0];
    const count = spec2[k][1];
    let n = 0;
    while (n < count && guard++ < 5000) {
      const x = next() % spec.grid.cols;
      const y = next() % spec.grid.rows;
      const key = x + ":" + y;
      if (used[key]) continue;
      used[key] = true;
      out.push({ id: kind[0] + (n + 1), kind: kind, x: x, y: y, taken: false });
      n++;
    }
  }
  return out;
}

export function findVersion(spec, versionId) {
  return spec.versions.filter((v) => v.id === versionId)[0] || null;
}

export function newState(spec, versionId) {
  const v = findVersion(spec, versionId);
  if (!v) return null;
  return {
    version: v.id,
    turnLimit: v.turnLimit,
    lightValue: v.lightValue,
    turn: 0,
    player: spec.start.slice(0),
    items: genObjects(spec, v),
    score: 0,
    status: "playing",
  };
}

export function cellAt(state, x, y) {
  for (let i = 0; i < state.items.length; i++) {
    if (state.items[i].x === x && state.items[i].y === y) return state.items[i];
  }
  return null;
}

export function step(spec, state, action) {
  const st = {
    version: state.version,
    turnLimit: state.turnLimit,
    lightValue: state.lightValue,
    turn: state.turn,
    player: [state.player[0], state.player[1]],
    items: state.items.map((it) => ({ id: it.id, kind: it.kind, x: it.x, y: it.y, taken: it.taken })),
    score: state.score,
    status: state.status,
  };
  if (st.status !== "playing") return { state: st, result: null };
  const d = DELTA.reduce((acc, pair) => (pair[0] === action ? pair[1] : acc), null);
  if (!d) return { state: st, result: null };
  const nx = st.player[0] + d[0];
  const ny = st.player[1] + d[1];
  const inside = nx >= 0 && ny >= 0 && nx < spec.grid.cols && ny < spec.grid.rows;
  if (inside) st.player = [nx, ny];
  st.turn = st.turn + 1;
  let collected = null;
  if (inside) {
    const cell = cellAt(st, nx, ny);
    if (cell) {
      if (cell.kind === "hazard") st.status = "lost";
      else if (cell.kind === "light" && cell.taken === false) {
        cell.taken = true;
        collected = cell.id;
        st.score = st.score + st.lightValue;
      }
    }
  }
  if (st.status === "playing" && st.turn >= st.turnLimit) st.status = "ended";
  return {
    state: st,
    result: {
      turn: st.turn,
      frame: st.turn * spec.framePerTurn,
      action: action,
      player: [st.player[0], st.player[1]],
      moved: inside,
      collected: collected,
      score: st.score,
      status: st.status,
      hash: hashState(st),
    },
  };
}

export function hashState(st) {
  const taken = st.items.filter((it) => it.taken).map((it) => it.id);
  taken.sort();
  const canon =
    st.version + "|" + st.turn + "|" + st.player[0] + "," + st.player[1] + "|" + st.score + "|" +
    st.status + "|" + taken.join(",");
  const codes = [];
  for (let i = 0; i < canon.length; i++) codes.push(canon.charCodeAt(i));
  const h = codes.reduce((acc, code) => {
    const x = (acc ^ code) >>> 0;
    return Math.imul(x, 16777619) >>> 0;
  }, 2166136261);
  return ("00000000" + h.toString(16)).slice(-8);
}

export function runActions(spec, versionId, actions) {
  let st = newState(spec, versionId);
  const results = [];
  for (const a of actions) {
    const r = step(spec, st, a);
    st = r.state;
    if (r.result !== null) results.push(r.result);
  }
  return { state: st, results: results };
}
