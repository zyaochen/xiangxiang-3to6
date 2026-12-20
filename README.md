# 想想的 3–6 岁成长手账（V4 可演进家庭成长系统）

> 献给**想想妈妈**和**想想**的 3–6 岁手绘成长全书：一套真正能用满 **3 年（36 个月 · 12 季度 · 1,095 个晚上）**、且能随着 **2026–2030 年 AI 演进持续生长**的零广告家庭手绘图书馆——包含 **8 大连号纯净分卷（`STAR-01` ~ `84`，共 85 篇 Markdown，约 84 万字符）**、**316 幅纯手绘 SVG 插画**、**82 个双幅手绘插画睡前故事（每篇 2 图）**、**结构化知识底座（`data/`）与妈妈零门槛 AI 副驾（`ai/`）**，以及可添加到手机 / iPad 主屏幕离线使用的 **PWA 手绘亲子互动游乐场**。

- **在线电子书（推荐妈妈收藏）**：<https://zyaochen.github.io/xiangxiang-3to6/>
- **离线 PWA 手绘亲子游乐场（本月成长雷达 · 82 图文故事馆 · 600 词库 · CPA 数感屋 · 情绪安全岛）**：<https://zyaochen.github.io/xiangxiang-3to6/playground/>
- **从总览开始**：[`book/README.md`](book/README.md) ｜ **结构化底座**：[`data/README.md`](data/README.md) ｜ **妈妈 AI 副驾**：[`ai/README.md`](ai/README.md)

![童话城堡与中国神话伙伴，一起陪想想从 3 岁长到 6 岁](book/assets/00-overview-02.svg)

## V4 四大核心升级

1. **8 大连号纯净分卷（彻底告别跳号与单章杂糅）**：
   - 卷一 `STAR-01~05` 总控日历与起步（12 季度跨卷总控索引表打通全书）
   - 卷二 `STAR-06~12` 幼儿心理健康与妈妈急救（7 篇独立卷）
   - 卷三 `STAR-13~24` 英语 600 核心词（W001–W600 + Dolch 100 视觉词）与 50 英文绘本
   - 卷四 `STAR-25~36` 新加坡 CPA 数学（45 组数分合 + 20 以内凑十破十平十 + 七巧板 + Bar Model 136 题）
   - 卷五 `STAR-37~46` 阅读表达 + **【新】中文象形识字 200 字** + **【新】精细动作前书写与艺术音乐** + **【新】AI 时代 20 个家庭科学实验与健康用 AI 公约**
   - 卷六 `STAR-47~53` 体育感统、女孩优雅体态（严守 6 岁前禁强制下腰）与 2h 户外护眼
   - 卷七 `STAR-54~80` **想想的双图睡前故事馆（82 个完整故事 · 每篇 2 幅手绘插画 = 164 图）**
   - 卷八 `STAR-81~84` 家庭工具箱 + **【新】妈妈 AI 副驾与 2026–2030 多模态演进手册**
2. **每个故事都有图，不再只有文字**：
   - 正文与游乐场内的 **全部 82 个故事** 均配齐「第一幕开场图 + 第二幕魔法时刻图」双幅手绘 SVG，游乐场故事卡片带实时手绘缩略图，点开即可进入双图绘本阅读器（支持 `停下来问想想` 高亮气泡与晚安咒语慢速朗读）。
3. **数据与呈现分离（`data/` SSOT）+ 零锁定 AI 副驾（`ai/`）**：
   - `data/curriculum.json`、`vocab_600.json`、`math_drills.json`、`stories.json` 由 `tools/sync_data.py` 统一提取并纳入 CI 校验；每个词与每个故事均预留 `assets.audio_url`（爸妈语音版）与 `assets.ai_illust_urls`（绘本高清图）演进槽位。
   - `ai/prompts/` 提供 5 套模型无关的妈妈提示词，复制即用。
4. **月龄自适应离线 PWA 游乐场**：
   - 妈妈仅在本地填入想想的出生年月（存本机 `localStorage`，绝不上传），游乐场自动计算当前月龄与季度（`Q01`–`Q12`），置顶推送本月词卡区间、CPA 数学模式、主打双图故事与厨房科学实验，支持添加到手机主屏幕离线使用。

## 隐私与内容边界

- 本书面向家庭温和启蒙与亲子陪伴，不替代儿保、心理专科、言语治疗或医疗诊断（`STAR-11` 专设正常阶段波动与建议就医红灯对照表）。
- 想想的真实出生年月、金句和进度仅保存在家庭本机浏览器 `localStorage`（支持本地 JSON 导出备份），严禁提交任何儿童真实姓名、照片或声音样本至公开仓库。
- 故事中中国神话取自公版经典意象，童话角色均为原创致敬形象；正版迪士尼分龄影片与中国神话绘本推荐收于 [`STAR-82`](book/82-curated-books-movies-myths.md)。

## 本地预览与全量校验

```bash
python3 tools/build_figures.py --check
python3 tools/sync_data.py --check
python3 tools/check_book.py --all
python3 -m unittest discover -s tools
python3 -m unittest discover -s docs-site
node --check playground/curriculum.js && node --check playground/stories.js && node --check playground/vocab.js && node --check playground/app.js && node --check playground/sw.js

pip install -r docs-site/requirements.txt
mkdocs serve
```

## 许可协议

MIT License，见 [`LICENSE`](LICENSE)。
