# 验收 rubric（16747 潮汐灯塔 · 试玩评审材料）

> 由 `rubric.json` 渲染，改分项只改 json 再重跑 `python3 render_rubric.py`。

计分：每项 0/1，按「关键项全过 + 总分比例」判读；关键项任一不过即整题不过；共 10 项。

## Q · 工程与轨迹口径

为什么考这一组：试玩评审素材的价值在于「可复算」：版本/生成/回合/哈希任何一处对不上，轨迹就不可信。

| 项 | 达标条件（是/否） | 判定依据 |
|:--|:--|:--|
| Q1 | 3 个版本的规则与生成指纹一致（LCG 逐格一致、版本参数可区分） | D1_versions_catalog / D2_objects_generation / D10_versions_differ 全过 |
| Q2 | 开局态、单步语义、出界耗回合、回合上限 ended、确定性与非法操作拒绝均正确 | D3_start_state / D4_step_and_hash / D7_out_of_bounds_consumes_turn / D8_turn_limit_ends_game / D9_determinism_and_invalid_action 全过 |
| Q3 | 3 份轨迹「磁盘 = 隐藏期望 = 页面重放」三方一致，且 frame=turn×12、final.hash=末步 hash | D5_trajectory_three_way / D6_trajectory_alignment_rules 全过 |
| Q4 | 5 条评审均可定位到版本+场景+回合范围，repro 可复现 observed 且与 expected 不同 | D11_review_located_and_reproducible 全过 |

## F · 可操作性

为什么考这一组：「工程能运行」不是能打开就算，要能按键玩、能切版本、能重开、能载场景。

| 项 | 达标条件（是/否） | 判定依据 |
|:--|:--|:--|
| F1 | 方向键移动推进回合、重开按钮与 R 键回到回合 0 | F1_arrow_keys_move / F3_reset_button / F4_key_r_reset 全过 |
| F2 | 版本下拉 3 项可切换、loadScene 复放到终态、非法版本/场景被拒 | F2_version_select / F5_load_scene / F7_invalid_scene_version_rejected 全过 |
| F3 | 读数含版本/回合/得分/状态，控制台无错误 | F6_readout_text / F8_console_clean 全过 |

## V · 画面与像素

为什么考这一组：轨迹里的「画面」要素要能对上像素，否则画面对齐是空话。

| 项 | 达标条件（是/否） | 判定依据 |
|:--|:--|:--|
| V1 | 800×480 画布与底色正确；起点守灯人、光点、礁石各自像素色正确 | V1_canvas_geometry_bg / V2_player_at_start / V3_light_pixel / V4_hazard_pixel 全过 |
| V2 | 走一步后新格有守灯人旧格清空；吃过的光点变灰 | V5_move_repaints_player / V6_taken_light_grey 全过 |
| V3 | 回合进度条按 480×turn/turnLimit 生长、失败横幅为 lost 色、右侧面板与留白正确 | V7_turn_progress_bar / V8_lost_banner / V9_panel_rect 全过 |

## 关键项（任一不过 = 整题不过）

Q1, Q3, Q4
