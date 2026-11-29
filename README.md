# APEC 2026 深圳 · 3D Deck

一个用 HTML + Three.js 做的 3D 网页幻灯片，介绍 2026 年 APEC 领导人会议。

在线观看：https://hhr-code.github.io/apec2026-deck/

操作：

- 桌面：`←` `→` 或空格翻页，`N` 显示备注。
- 手机：左右滑动翻页，轻点屏幕左/右 1/3 上一页/下一页，左上角「备注」看讲稿，双击进入全屏。
- 竖屏时副标题改由 HTML 渲染并按 `·` 分段折行，标题保留 3D 字形；横竖屏切换会自动重排。

## 内容来源

- 2026 APEC Leaders' Declaration（apec.org，2026-11）
- APEC 官网新闻稿：Xi to APEC Leaders: Asia-Pacific Cooperation Must Not Turn Backward（2026-11-19）
- APEC China 2026 官网（apec2026.cn）
- APEC 官网：APEC Economic Leaders' Week 2026 — Why It Matters

## 效果原子

每页 `fx` 由独立原子组合，可在 `outline.json` 里按页覆盖：

- `scene`: `starfield` `orbit` `pulse` `grid` `helix` `wave` `tower` `dominoes` `rain` `particles` `glow` `scanline` `swarm` `curve` `selectbox`
- `post`: 曝光 / 色调 / 对比 / 饱和 / 暗角 / 颗粒 / 色差 / 淡出
- `text`: 逐字动画样式（`rise` `blur` `drop` `fade` `typewriter`）与错峰
- `camera`: 视差 / 推拉 / 抖动 / 滚转
- `sceneFx`: `depth` 后移、`scale` 缩放、`offset` 平移，用来给文字让位
- `scrim`: 文字安全区衬底，`opacity` / `width` / `height` / `soft`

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
python3 tools/deck_build.py outline.json -o deck.html --offline
python3 tools/deck_offline.py deck.html
```

脚本来自 skills-market 仓库的 `3d-html-deck` skill。
