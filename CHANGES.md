# 变更记录

## v1（2026-12-28）
- 工程：`03_reference/game/`（`app/{spec,core,render,app}.js`，零依赖静态站点，12×8 网格回合制）。
- 版本：v0.1.0 / v0.2.0 / v0.3.0（规则参数写在真源 `versions[]`，可切版本）。
- 场景：s1/s2/s3（8/9/5 步），s3 撞礁失败；轨迹 3 份由 `hidden/build_oracle.py` 生成（Python 独立实现）。
- 评审：`reviews/review.json` 5 条（B-01..B-05），每条带 version/scene/回合范围/repro/check 可复算；`试玩评审.md` 人读版。
- 判分器：36 条断言（8 静态 + 11 数据 + 8 功能 + 9 视觉）。
- 四态：7 个缺陷变异体各自命中声明集；2 组等价内核实现（生成器流+TextEncoder / reduce+对象映射）全绿。
- 可供量：本包 3 版本 / 3 场景 / 3 轨迹 / 5 问题；同类可再供 36 组，约 8 组/周。
