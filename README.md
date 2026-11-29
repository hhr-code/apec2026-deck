# APEC 2026 深圳 · 3D Deck

一个用 HTML + Three.js 做的 3D 网页幻灯片，介绍 2026 年 APEC 领导人会议。

在线观看：https://hhr-code.github.io/apec2026-deck/

操作：`←` `→` 或空格翻页，`N` 显示备注。

## 内容来源

- 2026 APEC Leaders' Declaration（apec.org，2026-11）
- APEC 官网新闻稿：Xi to APEC Leaders: Asia-Pacific Cooperation Must Not Turn Backward（2026-11-19）
- APEC China 2026 官网（apec2026.cn）
- APEC 官网：APEC Economic Leaders' Week 2026 — Why It Matters

## 结构

```
outline.json          # 幻灯片大纲（内容源）
deck.html             # 生成的演示页
three.module.js       # 离线 Three.js
three.core.js         # 离线 Three.js 依赖
.github/workflows/    # 重建并部署 Pages
```

重新生成：

```sh
python3 deck_build.py outline.json -o deck.html --offline
python3 deck_offline.py deck.html
```

脚本来自 skills-market 仓库的 `3d-html-deck` skill。
