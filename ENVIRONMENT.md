# 环境要求

| 项 | 参考工程 | 判分器 |
|:--|:--|:--|
| 运行时 | 现代浏览器（ESM + Canvas 2D） | Python 3.10+ |
| 依赖 | 无（零外链、零第三方库、无素材文件） | playwright（本机 chromium） |
| 网络 | 不需要 | 不需要（本地 http.server） |
| 启动 | `cd 03_reference/game && python3 -m http.server 8000` | `python3 04_verifier/verify.py` |
| 降级 | — | `--skip-ui` 只跑 8 条静态断言（`VERIFY: PASS n=8 fail=0`），D/F/V 如实标注不可验 |
