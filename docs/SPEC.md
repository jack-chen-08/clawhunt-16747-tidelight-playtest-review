# SPEC · 16747 潮汐灯塔（试玩评审材料）

唯一真源：`02_input/spec/params.json`（canonical JSON 的 sha256 写入 `game/app/spec.js::SPEC_SHA256`）。

## 1. 游戏规则

- 网格 12×8，格 40px，原点 (40,60)；起点 (2,5)；每个方向键 = 一回合（U/D/L/R）。
- 出界：不移动，但仍消耗一回合、仍推进回合计数（`moved:false`）。
- 光点：进入未取光点所在格 → `score += lightValue`，该格 `taken = true`（不重复计分）。
- 礁石：进入即 `status = "lost"`（该步计回合），`lost` 后不再受理操作（`step` 返回 `result:null`）。
- 回合上限：`turn >= turnLimit` 且 `status == "playing"` → `status = "ended"`。
- 状态哈希 FNV-1a 32：`version|turn|px,py|score|status|已取光点id(升序,逗号)`。

## 2. 生成

`LCG: s = (s*75 + 74) % 65537`，种子 42。先光点（`lights`）、后礁石（`hazards`）；
每枚抽两次得 (x,y)；命中占用集（含起点）则丢弃重抽。

## 3. 轨迹与评审

- 轨迹：`{scene, sceneName, version, seed, framePerTurn, steps[], final{hash,score,status,turn}}`；
  `steps[i].turn == i+1`，`frame == turn*12`，`final.hash == steps[-1].hash`。
- 评审：`reviews/review.json::issues[]`，每条含 `version/scene/turnFrom/turnTo/observed/expected/repro/check`；
  `check` 由 `Lab.fieldAt(scene, turn, field)` 复算。

## 4. 探针

`Lab.versions/scenes/setVersion/getVersion/newGame/loadScene/getScene/state/step/history/runActions/trajectory/fieldAt`。
