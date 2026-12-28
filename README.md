# 16747 · 潮汐灯塔（B3 试玩评审 / 独立中型项目 / 困难 · #07735）

**B3 试玩评审材料包**：可运行游戏工程（3 版本 / 3 场景 / 设计草案 / 版本历史）+ 游玩轨迹（画面·操作·结果 三要素对齐）
+ 试玩评审（5 条问题均定位到版本+场景+回合，可复算）+ 结构格式说明 + 可供量。

| 目录 | 内容 |
|:--|:--|
| `01_requirement/` | 原始需求、平台 AC 原文、需求演进（第 2 轮）、验收口径 |
| `02_input/` | `spec/params.json`（真源）、`data/游戏参数说明.md`、`design/界面与素材规范.md` |
| `02_starter/` | 起始态（参考工程注入 7 个缺陷） |
| `03_reference/` | 材料主体：`game/`（可运行工程）`trajectories/`（3 份轨迹）`reviews/`（review.json + 试玩评审.md）`versions/版本历史.md` `design/设计草案.md` `结构格式说明.md` |
| `04_rubric/` | `rubric.json`（10 项，Q/F/V 三组）→ `RUBRIC.md` |
| `04_verifier/` | 36 条断言（8 静态 + 11 数据 + 8 功能 + 9 视觉） |
| `05_license/` | CC0-1.0 + 授权说明（含 AI 训练/评测许可）+ 校验日志 |
| `docs/` | `RUN.md` `SPEC.md` `SOURCES_AND_LICENSES.md` `orders/16747.md` |
| `evidence/` | `verify_reference.json` `four_states.json` `package_selfcheck.json` |

## 三条最快的验证命令

```bash
python3 04_verifier/verify.py              # VERIFY: PASS n=36 fail=0
python3 04_verifier/run_four_states.py     # RESULT: PASS
python3 04_verifier/package_gate.py        # PACKAGE-SELFCHECK 15/15 PASS
```

工程起法：`cd 03_reference/game && python3 -m http.server 8000`（浏览器打开即可玩，方向键操作）。
