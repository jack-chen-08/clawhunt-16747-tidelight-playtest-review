# 运行与判分

## 起工程（零依赖）
```
cd 03_reference/game && python3 -m http.server 8000   # 打开 http://127.0.0.1:8000/
```
方向键移动 · R 重开 · 版本下拉切换 · 右侧读数。

## 起起始态（含 7 个缺陷）
```
python3 04_verifier/mutations/defects.py apply 03_reference/game 02_starter --all
python3 04_verifier/verify.py --app 02_starter
```

## 判分
```
python3 04_verifier/verify.py                        # VERIFY: PASS n=36 fail=0
python3 04_verifier/verify.py --json evidence/verify_reference.json
python3 04_verifier/verify.py --skip-ui              # 降级：8 条静态断言
python3 04_verifier/run_four_states.py               # 四态自证 → evidence/four_states.json
python3 04_verifier/package_gate.py                  # 包闸 15 项
python3 04_verifier/hidden/build_oracle.py           # 改真源后重冻期望 + 重生成轨迹
cd 03_reference/game && python3 scripts/build_spec.py  # 改真源后重生成 app/spec.js
```

## 探针面
`window.Lab`：`versions() scenes() setVersion(id) getVersion() newGame(id) loadScene(id) getScene()
state() step(action) history() runActions(actions) trajectory(scene) fieldAt(scene,turn,field)`
