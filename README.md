# 想想的 3–6 岁成长手账

> 给爸爸妈妈和想想的 3–6 岁手绘成长指南与睡前童话神话集：覆盖**英语、数学、阅读、体育**四大主轴，共 **24 篇正文**、**75 幅纯手绘 SVG 插画**、**22 个完整睡前故事**、**100 个 5 分钟亲子小游戏**，以及一个可以在手机和 iPad 上直接打开玩的**手绘亲子互动游乐场**。

- **在线电子书（推荐手机 / iPad 阅读）**：<https://zyaochen.github.io/xiangxiang-3to6/>
- **手绘亲子互动游乐场**：<https://zyaochen.github.io/xiangxiang-3to6/playground/>
- **从总览开始**：[`book/README.md`](book/README.md)

![童话城堡与中国神话伙伴，一起陪想想从 3 岁长到 6 岁](book/assets/00-overview-02.svg)

## 这套系列能做什么

1. **爸爸妈妈共读的科学陪伴地图**：基于 2.5–6 岁儿童发展规律，每篇都拆清楚大脑/语言/数感/大肌肉的节奏、常见误区与温柔替代说法、夫妻接力分工表。
2. **晚上关灯前就能念的睡前故事**：每篇自带一个 2,000 字左右的原创睡前故事，把想想喜欢的童话魔法感与中国传统神话（哪吒、孙悟空、女娲、盘古、大禹、花木兰、嫦娥玉兔、神笔马良、十二生肖、东海龙宫）揉在一起，文中嵌好拟声词、重复节奏句与 3 处「停下来问想想」的互动提问。
3. **零成本亲子游戏 + 生活英语小口袋**：客厅抱枕、纸杯、厨房汤勺、楼下公园草坪就能玩起来，另附 100 个 5 分钟场景速查游戏卡（[`STAR-24`](book/24-story-index-and-100-games.md)）。
4. **全程手绘风纯 SVG + 亲子互动页**：75 幅暖白点阵手账风纯 SVG 插画（支持在线点击全屏放大给娃看图），以及零广告、支持语音朗读英语词卡与本地成长星星打卡的互动游乐场。

## 内容边界与说明

- 本书面向家庭温和启蒙与亲子陪伴，不替代医疗、儿保、言语治疗或专业体能康复诊断；运动章节中涉及柔韧与平衡的动作均以保护幼儿骨骼关节为前提。
- 故事中中国传统神话角色取自公版经典文化意象，童话城堡与森林伙伴均为原创致敬形象；正版迪士尼经典影片与中国神话绘本推荐清单单独收于 [`STAR-23`](book/23-curated-books-movies-myths.md)。

## 目录结构

```text
book/           STAR-00 总览与 STAR-01 ~ STAR-24 全文，assets/ 为 75 幅手绘 SVG
figures/        75 份手绘配图 JSON 规格（双引擎确定性生成）
playground/     手绘亲子互动游乐场（双语词卡 / 数感屋 / 故事骰子 / 运动转盘 / 星星墙）
tools/          sketch_svg.py + story_sketch.py + build_figures.py + check_book.py
docs-site/      MkDocs Material 暖纸手绘主题与构建钩子
```

## 本地预览与校验

```bash
# 校验全部 75 幅手绘 SVG 与 24 篇正文门禁
python3 tools/build_figures.py --check
python3 tools/check_book.py --all
python3 -m unittest discover -s tools
python3 -m unittest discover -s docs-site

# 本地启动在线电子书与互动游乐场
pip install -r docs-site/requirements.txt
mkdocs serve
```

## 许可协议

MIT License，见 [`LICENSE`](LICENSE)。
