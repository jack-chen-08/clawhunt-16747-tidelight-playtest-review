// 等价实现 1：生成器函数产生 LCG 流；哈希用 TextEncoder 的 UTF-8 字节；step 用 switch 分支。
function* lcgStream(seed, a, c, m) {
  let s = seed;
  while (true) {
    s = (s * a + c) % m;
    yield s;
  }
}

export function genObjects(spec, version) {
  const gen = lcgStream(version.seed, spec.rng.a, spec.rng.c, spec.rng.m);
  const cols = spec.grid.cols;
  const rows = spec.grid.rows;
  const occ = new Set();
  occ.add(`${spec.start[0]},${spec.start[1]}`);
  const items = [];
  const need = [["light", version.lights], ["hazard", version.hazards]];
  let guard = 0;
  for (const [kind, count] of need) {
    let placed = 0;
    while (placed < count && guard < 5000) {
      guard++;
      const x = gen.next().value % cols;
      const y = gen.next().value % rows;
      const key = `${x},${y}`;
      if (occ.has(key)) continue;
      occ.add(key);
      items.push({ id: `${kind[0]}${placed + 1}`, kind, x, y, taken: false });
      placed++;
    }
  }
  return items;
}

export function findVersion(spec, versionId) {
  for (const v of spec.versions) if (v.id === versionId) return v;
  return null;
}

export function newState(spec, versionId) {
  const version = findVersion(spec, versionId);
  if (!version) return null;
  return {
    version: version.id,
    turnLimit: version.turnLimit,
    lightValue: version.lightValue,
    turn: 0,
    player: [...spec.start],
    items: genObjects(spec, version),
    score: 0,
    status: "playing",
  };
}

export function cellAt(state, x, y) {
  for (const it of state.items) if (it.x === x && it.y === y) return it;
  return null;
}

export function step(spec, state, action) {
  const st = JSON.parse(JSON.stringify(state));
  if (st.status !== "playing") return { state: st, result: null };
  let dx = 0;
  let dy = 0;
  switch (action) {
    case "U": dy = -1; break;
    case "D": dy = 1; break;
    case "L": dx = -1; break;
    case "R": dx = 1; break;
    default: return { state: st, result: null };
  }
  const nx = st.player[0] + dx;
  const ny = st.player[1] + dy;
  const inside = nx >= 0 && ny >= 0 && nx < spec.grid.cols && ny < spec.grid.rows;
  if (inside) st.player = [nx, ny];
  st.turn += 1;
  let collected = null;
  if (inside) {
    const cell = cellAt(st, nx, ny);
    if (cell && cell.kind === "hazard") st.status = "lost";
    if (cell && cell.kind === "light" && !cell.taken) {
      cell.taken = true;
      collected = cell.id;
      st.score += st.lightValue;
    }
  }
  if (st.status === "playing" && st.turn >= st.turnLimit) st.status = "ended";
  return {
    state: st,
    result: {
      turn: st.turn,
      frame: st.turn * spec.framePerTurn,
      action,
      player: [...st.player],
      moved: inside,
      collected,
      score: st.score,
      status: st.status,
      hash: hashState(st),
    },
  };
}

export function hashState(st) {
  const canon =
    `${st.version}|${st.turn}|${st.player[0]},${st.player[1]}|${st.score}|${st.status}|` +
    st.items.filter((it) => it.taken).map((it) => it.id).sort().join(",");
  const bytes = new TextEncoder().encode(canon);
  let h = 0x811c9dc5;
  for (const b of bytes) {
    h ^= b;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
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
