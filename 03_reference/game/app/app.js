import SPEC from "./spec.js";
import { newState, step as coreStep, hashState, runActions } from "./core.js";
import { drawFrame } from "./render.js";

const stage = document.getElementById("stage");
const ctx = stage.getContext("2d");
const verSel = document.getElementById("version");
const readout = document.getElementById("readout");

const state = {
  versionId: SPEC.defaultVersion,
  sceneId: null,
  game: newState(SPEC, SPEC.defaultVersion),
  history: [],
};

function paint() {
  drawFrame(ctx, SPEC, state.game);
  if (readout) {
    readout.textContent =
      "版本 " + state.game.version + " · 回合 " + state.game.turn + "/" + state.game.turnLimit +
      " · 得分 " + state.game.score + " · 状态 " + state.game.status;
  }
  if (verSel) verSel.value = state.versionId;
  document.body.dataset.status = state.game.status;
  document.body.dataset.turn = String(state.game.turn);
}

function setVersion(id) {
  if (!SPEC.versions.some((v) => v.id === id)) return false;
  state.versionId = id;
  state.game = newState(SPEC, id);
  state.history = [];
  paint();
  return true;
}

function newGame(versionId) {
  const id = versionId || state.versionId;
  return setVersion(id);
}

function doStep(action) {
  const r = coreStep(SPEC, state.game, action);
  state.game = r.state;
  if (r.result) state.history.push(r.result);
  paint();
  return r.result;
}

function loadScene(sceneId) {
  const sc = SPEC.scenes.find((s) => s.id === sceneId);
  if (!sc) return false;
  state.sceneId = sc.id;
  state.versionId = sc.version;
  state.game = newState(SPEC, sc.version);
  state.history = [];
  for (const a of sc.actions) {
    const r = coreStep(SPEC, state.game, a);
    state.game = r.state;
    if (r.result) state.history.push(r.result);
  }
  paint();
  return true;
}

function snapshot() {
  return {
    version: state.game.version,
    turn: state.game.turn,
    turnLimit: state.game.turnLimit,
    player: state.game.player.slice(),
    score: state.game.score,
    status: state.game.status,
    scene: state.sceneId,
    hash: hashState(state.game),
    items: state.game.items.map((it) => ({ id: it.id, kind: it.kind, x: it.x, y: it.y, taken: it.taken })),
  };
}

window.Lab = {
  versions: () => SPEC.versions.map((v) => ({ ...v })),
  scenes: () => SPEC.scenes.map((s) => ({ id: s.id, name: s.name, version: s.version, actions: s.actions.slice() })),
  setVersion,
  getVersion: () => state.versionId,
  newGame,
  loadScene,
  getScene: () => state.sceneId,
  state: snapshot,
  step: doStep,
  history: () => state.history.map((r) => ({ ...r, player: r.player.slice() })),
  runActions: (actions) => {
    const out = runActions(SPEC, state.versionId, actions);
    return { results: out.results, finalHash: hashState(out.state), final: out.state.player.slice() };
  },
  trajectory: (sceneId) => {
    const sc = SPEC.scenes.find((s) => s.id === sceneId);
    if (!sc) return null;
    const out = runActions(SPEC, sc.version, sc.actions);
    return {
      scene: sc.id,
      sceneName: sc.name,
      version: sc.version,
      seed: SPEC.rng.seed,
      framePerTurn: SPEC.framePerTurn,
      steps: out.results,
      final: {
        hash: hashState(out.state),
        score: out.state.score,
        status: out.state.status,
        turn: out.state.turn,
      },
    };
  },
  fieldAt: (sceneId, turn, field) => {
    const sc = SPEC.scenes.find((s) => s.id === sceneId);
    if (!sc) return null;
    const out = runActions(SPEC, sc.version, sc.actions.slice(0, turn));
    const st = out.state;
    if (field === "score") return st.score;
    if (field === "status") return st.status;
    if (field === "turn") return st.turn;
    if (field === "player") return st.player.slice();
    return null;
  },
};

if (verSel) {
  verSel.innerHTML = SPEC.versions.map((v) => '<option value="' + v.id + '">' + v.name + " (" + v.id + ")</option>").join("");
  verSel.addEventListener("change", () => setVersion(verSel.value));
}
document.getElementById("reset").addEventListener("click", () => newGame(state.versionId));

window.addEventListener("keydown", (e) => {
  const map = { ArrowUp: "U", ArrowDown: "D", ArrowLeft: "L", ArrowRight: "R" };
  if (map[e.key]) {
    e.preventDefault();
    doStep(map[e.key]);
  } else if (e.key === "r" || e.key === "R") {
    newGame(state.versionId);
  }
});

paint();
window.__LAB_READY = true;
