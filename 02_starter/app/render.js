// 绘制层：网格 + 光点/礁石 + 守灯人 + 右侧面板 + 回合进度条 + 状态横幅。
export function drawFrame(ctx, spec, st) {
  const cv = spec.canvas;
  const g = spec.grid;
  const P = spec.palette;
  ctx.fillStyle = P.bg;
  ctx.fillRect(0, 0, cv.w, cv.h);
  // 网格
  ctx.strokeStyle = P.grid;
  ctx.lineWidth = 1;
  for (let c = 0; c <= g.cols; c++) {
    ctx.beginPath();
    ctx.moveTo(g.ox + c * g.cell + 0.5, g.oy + 0.5);
    ctx.lineTo(g.ox + c * g.cell + 0.5, g.oy + g.rows * g.cell + 0.5);
    ctx.stroke();
  }
  for (let r = 0; r <= g.rows; r++) {
    ctx.beginPath();
    ctx.moveTo(g.ox + 0.5, g.oy + r * g.cell + 0.5);
    ctx.lineTo(g.ox + g.cols * g.cell + 0.5, g.oy + r * g.cell + 0.5);
    ctx.stroke();
  }
  // 物品
  for (const it of st.items) {
    const x = g.ox + it.x * g.cell + 6;
    const y = g.oy + it.y * g.cell + 6;
    const s = g.cell - 12;
    if (it.kind === "light") {
      ctx.fillStyle = it.taken ? P.lightDone : P.light;
      ctx.beginPath();
      ctx.arc(x + s / 2, y + s / 2, s / 2, 0, Math.PI * 2);
      ctx.fill();
    } else {
      ctx.fillStyle = P.hazard;
      ctx.fillRect(x, y, s, s);
    }
  }
  // 守灯人
  ctx.fillStyle = P.player;
  ctx.fillRect(g.ox + st.player[0] * g.cell + 7, g.oy + st.player[1] * g.cell + 7, g.cell - 14, g.cell - 14);
  // 右侧面板
  ctx.fillStyle = P.panel;
  ctx.fillRect(560, 60, 210, 320);
  // 回合进度条
  const w = Math.round((480 * Math.min(st.turn, st.turnLimit)) / st.turnLimit);
  if (w > 0) {
    ctx.fillStyle = P.bar;
    ctx.fillRect(40, 420, w, 14);
  }
  // 状态横幅
  if (st.status === "lost") {
    ctx.fillStyle = P.lost;
    ctx.fillRect(40, 20, 480, 24);
  } else if (st.status === "ended") {
    ctx.fillStyle = P.bar;
    ctx.fillRect(40, 20, 480, 24);
  }
}
