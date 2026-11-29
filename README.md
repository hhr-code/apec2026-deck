# APEC 2026 深圳 · 3D Deck

一个用 HTML + Three.js 做的 3D 网页幻灯片，梳理 2026 年 APEC 领导人会议的议程、成果与后续安排。

共 11 页：会议概况 → 75 项成果 → 三大优先方向 → 问题与成果对应 → 贸易数字化 → 互联互通 → AI 与就业 → 包容与可持续 → 机制成果 → 深圳角色 → 下一站。每页备注里有更细的条款与出处，按 `N` 或点左上角「备注」查看。

在线观看：https://hhr-code.github.io/apec2026-deck/

操作：

- 桌面：`←` `→` 或空格翻页，`N` 显示备注。
- 手机：左右滑动翻页，轻点屏幕左/右 1/3 上一页/下一页，左上角「备注」看讲稿，双击进入全屏。
- 竖屏时副标题改由 HTML 渲染并按 `·` 分段折行，标题保留 3D 字形；横竖屏切换会自动重排。

## 内容来源

- 2026 APEC Leaders' Declaration（Shenzhen Outlook，apec.org）
- APEC Trade Digitalization Cooperation Framework (2027-2030)（apec.org）
- APEC Connectivity Blueprint（apec.org）
- APEC Statement on Harnessing Digital and Emerging Technologies for Employment and Prosperity（apec.org）
- 澎湃新闻《深圳 APEC 落幕：如何理解这场峰会的历史坐标》（2026-11-23）
- 求是网《从金句读懂 APEC“中国年”》（2026-11-21）
- APEC China 2026 官网（apec2026.cn）

数字口径：75 项成果（18 份成果文件 / 3 项中方举措 / 54 项务实合作）来自澎湃新闻会后梳理；亚太经济占比、深圳经济与研发数据来自求是网报道。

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
