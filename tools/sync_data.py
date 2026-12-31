#!/usr/bin/env python3
"""Single Source of Truth (SSOT) sync & CI validator for data/ and playground/.

Extracts structured JSON datasets directly from book/ chapters:
  - data/curriculum.json  : 12-quarter (30-66m) cross-volume growth graph
  - data/vocab_600.json   : 600 graded English words (W001-W600) + multimodal slots
  - data/math_drills.json : Singapore CPA structured drills from STAR-30..33
  - data/stories.json     : 82 bedtime stories with full text + 2 hand-drawn SVG refs each
And generates zero-dependency browser bundles for the offline PWA playground:
  - playground/curriculum.js
  - playground/vocab.js
  - playground/stories.js

Usage:
  python3 tools/sync_data.py          # regenerate data/*.json & playground/*.js
  python3 tools/sync_data.py --check  # verify committed files are in sync (CI gate)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
DATA_DIR = ROOT / "data"
PG_DIR = ROOT / "playground"

CURRICULUM: list[dict] = [
    {
        "id": "Q01",
        "year": 1,
        "label": "3 岁 Q1（30–33 个月）",
        "months": [30, 33],
        "theme": "安全感扎根 · 听韵律 · 摸懂 1–3",
        "calendar_slug": "03-year1-calendar-30-to-42m",
        "mind": [
            {
                "code": "STAR-06",
                "slug": "06-psy-secure-attachment",
                "title": "安全依恋与分离焦虑",
            },
            {
                "code": "STAR-12",
                "slug": "12-psy-mom-sos-and-emotion-guide",
                "title": "妈妈情绪树洞与急救",
            },
        ],
        "english": {
            "slug": "13-en-rhythm-and-ears",
            "vocab_chapter": "18-en-vocab-200-age3to4",
            "vocab_range": ["W001", "W050"],
            "tier": "3–4 岁 · 200 词",
        },
        "math": {
            "slug": "25-math-counting-and-sorting",
            "focus": "一一对应点数与颜色形状分类",
            "playground_mode": "count",
        },
        "reading_art_ai": [
            {
                "code": "STAR-37",
                "slug": "37-read-dialogic-reading",
                "title": "对话式亲子共读",
            },
            {
                "code": "STAR-45",
                "slug": "45-art-fine-motor-prewriting-music",
                "title": "撕纸抓握与自由涂鸦",
            },
        ],
        "pe": {
            "slug": "48-pe-sensory-and-balance",
            "focus": "客厅枕头山前庭与本体觉平衡",
        },
        "story_chapters": ["55-story-cozy-home-1", "62-story-snow-castle-1"],
        "science_exp": "S01 橘子救生衣（浮与沉）",
        "milestones": [
            "建立睡前固定阅读与拥抱仪式",
            "喜欢听英文律动童谣并跟着摇摆",
            "手口一致数清 1–3 个实物",
        ],
    },
    {
        "id": "Q02",
        "year": 1,
        "label": "3 岁 Q2（33–36 个月）",
        "months": [33, 36],
        "theme": "情绪命名 · 生活短句 · 一眼识数",
        "calendar_slug": "03-year1-calendar-30-to-42m",
        "mind": [
            {
                "code": "STAR-07",
                "slug": "07-psy-emotion-regulation",
                "title": "情绪大脑与冷静安全岛",
            }
        ],
        "english": {
            "slug": "13-en-rhythm-and-ears",
            "vocab_chapter": "18-en-vocab-200-age3to4",
            "vocab_range": ["W051", "W100"],
            "tier": "3–4 岁 · 200 词",
        },
        "math": {
            "slug": "30-math-cpa-bonds-within-10",
            "focus": "一眼识数（1–4）与数量守恒",
            "playground_mode": "count",
        },
        "reading_art_ai": [
            {
                "code": "STAR-42",
                "slug": "42-read-36-picturebook-scripts",
                "title": "3 岁绘本逐页提问",
            },
            {
                "code": "STAR-46",
                "slug": "46-ai-era-curiosity-20-experiments",
                "title": "厨房科学小实验 S01–S04",
            },
        ],
        "pe": {
            "slug": "54-pe-eyes-sleep-nutrition",
            "focus": "每天 2 小时自然光户外 + 11 小时好眠",
        },
        "story_chapters": ["56-story-en-magic-1", "67-story-nezha-1"],
        "science_exp": "S04 会走路的彩虹水",
        "milestones": [
            "能在冷静安全岛吹泡泡降温",
            "听懂 30 句吃饭洗澡睡前英文短句",
            "一眼看出 2 颗或 3 颗草莓",
        ],
    },
    {
        "id": "Q03",
        "year": 1,
        "label": "3 岁 Q3（36–39 个月）",
        "months": [36, 39],
        "theme": "入园温和过渡 · 身体边界 · 2–5 分合",
        "calendar_slug": "03-year1-calendar-30-to-42m",
        "mind": [
            {
                "code": "STAR-06",
                "slug": "06-psy-secure-attachment",
                "title": "30 秒告别仪式",
            },
            {
                "code": "STAR-09",
                "slug": "09-psy-body-boundaries-safety",
                "title": "泳衣隐私边界启蒙",
            },
        ],
        "english": {
            "slug": "14-en-daily-life-talk",
            "vocab_chapter": "18-en-vocab-200-age3to4",
            "vocab_range": ["W101", "W150"],
            "tier": "3–4 岁 · 200 词",
        },
        "math": {
            "slug": "26-math-number-bonds-ten",
            "focus": "用积木和草莓摸懂 2–5 的数分合",
            "playground_mode": "tenframe",
        },
        "reading_art_ai": [
            {
                "code": "STAR-38",
                "slug": "38-read-emotion-and-empathy",
                "title": "情绪命名与共情绘本",
            },
            {
                "code": "STAR-43",
                "slug": "43-read-20-habit-roleplays",
                "title": "坏习惯变魔法玩偶剧",
            },
        ],
        "pe": {
            "slug": "49-pe-run-jump-coordination",
            "focus": "双脚连续跳与滑步车起步",
        },
        "story_chapters": ["58-story-math-treasures-1", "64-story-animal-town-1"],
        "science_exp": "S05 小苏打彩虹火山",
        "milestones": [
            "用固定告别仪式平稳应对入园分离",
            "知道泳衣覆盖处别人不能碰",
            "用实物摆出 5 可以分成 2 和 3",
        ],
    },
    {
        "id": "Q04",
        "year": 1,
        "label": "3 岁 Q4（39–42 个月）",
        "months": [39, 42],
        "theme": "过程型夸奖 · 200 词收官 · 6–10 分合",
        "calendar_slug": "03-year1-calendar-30-to-42m",
        "mind": [
            {
                "code": "STAR-08",
                "slug": "08-psy-confidence-growth-mindset",
                "title": "女孩自信与过程型夸奖",
            }
        ],
        "english": {
            "slug": "14-en-daily-life-talk",
            "vocab_chapter": "18-en-vocab-200-age3to4",
            "vocab_range": ["W151", "W200"],
            "tier": "3–4 岁 · 200 词",
        },
        "math": {
            "slug": "30-math-cpa-bonds-within-10",
            "focus": "十格阵看见 6–10 的组成与好朋友数",
            "playground_mode": "tenframe",
        },
        "reading_art_ai": [
            {
                "code": "STAR-45",
                "slug": "45-art-fine-motor-prewriting-music",
                "title": "衣夹夹绒球与水彩滴管",
            },
            {
                "code": "STAR-42",
                "slug": "42-read-36-picturebook-scripts",
                "title": "绘本提问脚本 7–12",
            },
        ],
        "pe": {
            "slug": "52-pe-36m-seasonal-plan",
            "focus": "公园抛接软球与四季户外探索",
        },
        "story_chapters": ["65-story-ocean-mermaid-1", "71-story-wukong-1"],
        "science_exp": "S06 逃跑的胡椒粉细菌",
        "milestones": [
            "完成第一年 200 个生活英文高频词浸泡",
            "看到十格阵 7 个点能说出还差 3 个满 10",
            "遇到搭积木倒塌愿意再试一次",
        ],
    },
    {
        "id": "Q05",
        "year": 2,
        "label": "4 岁 Q1（42–45 个月）",
        "months": [42, 45],
        "theme": "说「不」的勇气 · 绘本扮演 · 45 组数分合",
        "calendar_slug": "04-year2-calendar-42-to-54m",
        "mind": [
            {
                "code": "STAR-10",
                "slug": "10-psy-social-empathy-say-no",
                "title": "同伴社交与说不的勇气",
            }
        ],
        "english": {
            "slug": "15-en-picturebook-roleplay",
            "vocab_chapter": "19-en-vocab-200-age4to5",
            "vocab_range": ["W201", "W250"],
            "tier": "4–5 岁 · 200 词",
        },
        "math": {
            "slug": "30-math-cpa-bonds-within-10",
            "focus": "熟玩 2–10 全部 45 组数分合",
            "playground_mode": "tenframe",
        },
        "reading_art_ai": [
            {
                "code": "STAR-38",
                "slug": "38-read-emotion-and-empathy",
                "title": "共情与角色换位",
            },
            {
                "code": "STAR-45",
                "slug": "45-art-fine-motor-prewriting-music",
                "title": "安全圆头剪刀剪纸条",
            },
        ],
        "pe": {
            "slug": "53-pe-girl-grace-and-5-skills",
            "focus": "单手拍球启蒙与核心平衡",
        },
        "story_chapters": ["63-story-snow-castle-2", "68-story-nezha-2"],
        "science_exp": "S08 一根棉线钓起冰块",
        "milestones": [
            "被抢玩具时会大声说「我在玩，等我玩完给你」",
            "把动画和绘本短句演成整句台词",
            "玩转 10 以内分合不掰手指",
        ],
    },
    {
        "id": "Q06",
        "year": 2,
        "label": "4 岁 Q2（45–48 个月）",
        "months": [45, 48],
        "theme": "看图编故事 · 七巧板对称 · 磁铁静电",
        "calendar_slug": "04-year2-calendar-42-to-54m",
        "mind": [
            {
                "code": "STAR-07",
                "slug": "07-psy-emotion-regulation",
                "title": "羞耻与害怕的温柔承接",
            }
        ],
        "english": {
            "slug": "15-en-picturebook-roleplay",
            "vocab_chapter": "19-en-vocab-200-age4to5",
            "vocab_range": ["W251", "W300"],
            "tier": "4–5 岁 · 200 词",
        },
        "math": {
            "slug": "32-math-cpa-geometry-space",
            "focus": "七巧板拼造型与轴对称剪雪花",
            "playground_mode": "pattern",
        },
        "reading_art_ai": [
            {
                "code": "STAR-39",
                "slug": "39-read-story-structure",
                "title": "四段式看图编故事",
            },
            {
                "code": "STAR-46",
                "slug": "46-ai-era-curiosity-20-experiments",
                "title": "磁铁迷宫与静电蝴蝶",
            },
        ],
        "pe": {
            "slug": "50-pe-rhythm-flexibility-dance",
            "focus": "安全韵律拉伸（严守禁强制下腰红线）",
        },
        "story_chapters": ["66-story-magic-forest-1", "72-story-wukong-2"],
        "science_exp": "S09 磁铁寻宝大迷宫",
        "milestones": [
            "能用「谁-难题-办法-结局」编一个 1 分钟小故事",
            "亲手剪出对称雪花并拼出 4 种七巧板动物",
            "自然吐出 100+ 句生活英文",
        ],
    },
    {
        "id": "Q07",
        "year": 2,
        "label": "4 岁 Q3（48–51 个月）",
        "months": [48, 51],
        "theme": "26 字母小精灵 · 象形汉字起步 · 双十格阵",
        "calendar_slug": "04-year2-calendar-42-to-54m",
        "mind": [
            {
                "code": "STAR-08",
                "slug": "08-psy-confidence-growth-mindset",
                "title": "用 Yet 告别怕画歪的完美主义",
            }
        ],
        "english": {
            "slug": "16-en-phonics-magic",
            "vocab_chapter": "19-en-vocab-200-age4to5",
            "vocab_range": ["W301", "W350"],
            "tier": "4–5 岁 · 200 词",
        },
        "math": {
            "slug": "31-math-cpa-within-20-arithmetic",
            "focus": "认识 11–20 位值与双十格阵凑十起步",
            "playground_mode": "make20",
        },
        "reading_art_ai": [
            {
                "code": "STAR-44",
                "slug": "44-read-200-pictograph-characters",
                "title": "中文象形汉字 C001–C060",
            },
            {
                "code": "STAR-45",
                "slug": "45-art-fine-motor-prewriting-music",
                "title": "折纸小船与迷宫控笔",
            },
        ],
        "pe": {
            "slug": "50-pe-rhythm-flexibility-dance",
            "focus": "无绳空跳节拍与两轮车平衡",
        },
        "story_chapters": ["59-story-math-empathy-2", "75-story-ancient-myth-1"],
        "science_exp": "S12 一张纸桥扛小车",
        "milestones": [
            "听音辨别 26 个字母小精灵发音",
            "看懂 13 是一个十和三个一",
            "通过字源画谜开心认识 50 个象形字",
        ],
    },
    {
        "id": "Q08",
        "year": 2,
        "label": "4 岁 Q4（51–54 个月）",
        "months": [51, 54],
        "theme": "家庭气候自检 · CVC 拼读 · 规律与测量",
        "calendar_slug": "04-year2-calendar-42-to-54m",
        "mind": [
            {
                "code": "STAR-11",
                "slug": "11-psy-family-climate-and-redflags",
                "title": "足够好的妈妈自检 5 问",
            }
        ],
        "english": {
            "slug": "23-en-phonics-26-letters-cvc",
            "vocab_chapter": "19-en-vocab-200-age4to5",
            "vocab_range": ["W351", "W400"],
            "tier": "4–5 岁 · 200 词",
        },
        "math": {
            "slug": "28-math-patterns-and-measure",
            "focus": "厨房测量、ABC/AAB 规律与破十法启蒙",
            "playground_mode": "pattern",
        },
        "reading_art_ai": [
            {
                "code": "STAR-40",
                "slug": "40-read-myth-and-fairytale",
                "title": "中国神话与童话对照读",
            },
            {
                "code": "STAR-46",
                "slug": "46-ai-era-curiosity-20-experiments",
                "title": "绿豆芽观察日记",
            },
        ],
        "pe": {
            "slug": "54-pe-eyes-sleep-nutrition",
            "focus": "视力远视储备保护与均衡餐盘",
        },
        "story_chapters": ["69-story-nezha-3", "76-story-ancient-myth-2"],
        "science_exp": "S13 厨房窗台绿豆芽日记",
        "milestones": [
            "能拼读 cat/hat/sun 等简单 CVC 词族",
            "发现并续写 AAB/ABB 复杂规律",
            "累计积累 400 个英语核心高频词",
        ],
    },
    {
        "id": "Q09",
        "year": 3,
        "label": "5 岁 Q1（54–57 个月）",
        "months": [54, 57],
        "theme": "20 以内凑十破十 · 象形字 120 · 连续跳绳",
        "calendar_slug": "05-year3-calendar-54-to-66m",
        "mind": [
            {
                "code": "STAR-10",
                "slug": "10-psy-social-empathy-say-no",
                "title": "面对同伴排挤的底气与界限",
            }
        ],
        "english": {
            "slug": "16-en-phonics-magic",
            "vocab_chapter": "20-en-vocab-200-age5to6",
            "vocab_range": ["W401", "W450"],
            "tier": "5–6 岁 · 200 词",
        },
        "math": {
            "slug": "31-math-cpa-within-20-arithmetic",
            "focus": "告别掰手指：熟练 20 以内凑十/破十/平十",
            "playground_mode": "make20",
        },
        "reading_art_ai": [
            {
                "code": "STAR-44",
                "slug": "44-read-200-pictograph-characters",
                "title": "中文象形汉字 C061–C120",
            },
            {
                "code": "STAR-45",
                "slug": "45-art-fine-motor-prewriting-music",
                "title": "筷子夹豆与放松三指握笔",
            },
        ],
        "pe": {
            "slug": "51-pe-endurance-rules-teamwork",
            "focus": "连跳 10–20 个跳绳与输得起练习",
        },
        "story_chapters": ["60-story-myth-courage", "77-story-ancient-myth-3"],
        "science_exp": "S15 热胀冷缩吹气球",
        "milestones": [
            "用双十格阵口算 8+5、14-6 清晰讲出算理",
            "自然用三指轻捏短三角笔给自己的画签名",
            "能接力朗读绘本中的 100+ 中文熟字",
        ],
    },
    {
        "id": "Q10",
        "year": 3,
        "label": "5 岁 Q2（57–60 个月）",
        "months": [57, 60],
        "theme": "英文分级阅读 · 天平等量代换 · 用 AI 公约",
        "calendar_slug": "05-year3-calendar-54-to-66m",
        "mind": [
            {
                "code": "STAR-09",
                "slug": "09-psy-body-boundaries-safety",
                "title": "安全求助圈与走失演练",
            }
        ],
        "english": {
            "slug": "17-en-graded-reading-storyteller",
            "vocab_chapter": "20-en-vocab-200-age5to6",
            "vocab_range": ["W451", "W500"],
            "tier": "5–6 岁 · 200 词",
        },
        "math": {
            "slug": "33-math-cpa-logic-bar-model",
            "focus": "天平等量代换、认识整点半点与超市找零",
            "playground_mode": "balance",
        },
        "reading_art_ai": [
            {
                "code": "STAR-41",
                "slug": "41-read-bridge-books-curiosity",
                "title": "桥梁书起步与提问本",
            },
            {
                "code": "STAR-46",
                "slug": "46-ai-era-curiosity-20-experiments",
                "title": "家庭健康用 AI 五条红线",
            },
        ],
        "pe": {
            "slug": "53-pe-girl-grace-and-5-skills",
            "focus": "游泳水性与单杠悬垂核心力量",
        },
        "story_chapters": ["70-story-nezha-4", "78-story-ancient-myth-4"],
        "science_exp": "S17 柠檬汁隐形魔法信",
        "milestones": [
            "认读首批 50 个 Dolch 视觉词并读初阶分级书",
            "用天平思想解出 1 个西瓜=2 个苹果代换题",
            "养成问 AI 前先自己猜 30 秒的批判习惯",
        ],
    },
    {
        "id": "Q11",
        "year": 3,
        "label": "5 岁 Q3（60–63 个月）",
        "months": [60, 63],
        "theme": "Bar Model 应用题 · 200 汉字桥梁书 · 英文讲神话",
        "calendar_slug": "05-year3-calendar-54-to-66m",
        "mind": [
            {
                "code": "STAR-11",
                "slug": "11-psy-family-climate-and-redflags",
                "title": "学龄前心理红灯自查与情绪底气",
            }
        ],
        "english": {
            "slug": "17-en-graded-reading-storyteller",
            "vocab_chapter": "20-en-vocab-200-age5to6",
            "vocab_range": ["W501", "W550"],
            "tier": "5–6 岁 · 200 词",
        },
        "math": {
            "slug": "33-math-cpa-logic-bar-model",
            "focus": "新加坡 Bar Model 画长条图解应用题",
            "playground_mode": "clock",
        },
        "reading_art_ai": [
            {
                "code": "STAR-44",
                "slug": "44-read-200-pictograph-characters",
                "title": "200 汉字收官与偏旁拼字",
            },
            {
                "code": "STAR-42",
                "slug": "42-read-36-picturebook-scripts",
                "title": "高阶思辨绘本脚本",
            },
        ],
        "pe": {
            "slug": "51-pe-endurance-rules-teamwork",
            "focus": "家庭接力赛与团队协作规则",
        },
        "story_chapters": [
            "61-story-pe-champions",
            "79-story-festivals-1",
            "80-story-festivals-2",
        ],
        "science_exp": "S19 会弹跳的透明软鸡蛋",
        "milestones": [
            "用 3–5 句连贯英文讲述小哪吒或花木兰",
            "画长条图解决「多多少/还剩多少/排队重叠」",
            "独立读完第一本 100–200 字中文桥梁书",
        ],
    },
    {
        "id": "Q12",
        "year": 3,
        "label": "5 岁 Q4（63–66 个月）",
        "months": [63, 66],
        "theme": "零焦虑毕业 · 600 词总汇 · 迈向小学一年级",
        "calendar_slug": "05-year3-calendar-54-to-66m",
        "mind": [
            {
                "code": "STAR-06",
                "slug": "06-psy-secure-attachment",
                "title": "小学新安全基地建立",
            },
            {
                "code": "STAR-12",
                "slug": "12-psy-mom-sos-and-emotion-guide",
                "title": "妈妈三年毕业自我关怀",
            },
        ],
        "english": {
            "slug": "20-en-vocab-200-age5to6",
            "vocab_chapter": "20-en-vocab-200-age5to6",
            "vocab_range": ["W551", "W600"],
            "tier": "5–6 岁 · 200 词",
        },
        "math": {
            "slug": "36-math-boardgames-and-bridge",
            "focus": "18 款数学桌游综合实战与认时钟",
            "playground_mode": "clock",
        },
        "reading_art_ai": [
            {
                "code": "STAR-46",
                "slug": "46-ai-era-curiosity-20-experiments",
                "title": "科学实验收官与好奇心保护",
            },
            {
                "code": "STAR-97",
                "slug": "97-ai-copilot-and-evolution-guide",
                "title": "印制《想想 3–6 岁纪念绘本》",
            },
        ],
        "pe": {
            "slug": "53-pe-girl-grace-and-5-skills",
            "focus": "五大运动技能从容收官与体态护航",
        },
        "story_chapters": [
            "57-story-en-read-2",
            "74-story-wukong-4",
            "81-story-zodiac-1",
        ],
        "science_exp": "S20 阳光泡泡里的隐形彩虹",
        "milestones": [
            "稳稳掌握 600 英语核心词 + 100 视觉词",
            "专注静坐 20 分钟、会整理书包、敢向老师求助",
            "眼里有光、心里有爱，自信拥抱小学生活",
        ],
    },
]


def _quarter_for_word(wid: str) -> str:
    n = int(wid[1:])
    q = min(12, max(1, (n - 1) // 50 + 1))
    return f"Q{q:02d}"


def extract_vocab() -> list[dict]:
    files = [
        ("18-en-vocab-200-age3to4.md", "3–4 岁 · 200 词"),
        ("19-en-vocab-200-age4to5.md", "4–5 岁 · 200 词"),
        ("20-en-vocab-200-age5to6.md", "5–6 岁 · 200 词"),
    ]
    visuals_path = DATA_DIR / "vocab_visuals.json"
    visuals_map: dict[str, dict] = (
        json.loads(visuals_path.read_text(encoding="utf-8"))
        if visuals_path.exists()
        else {}
    )
    row_re = re.compile(
        r"^\|\s*(W\d{3})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$"
    )
    items: list[dict] = []
    for fname, tier in files:
        cat = "日常基础"
        for line in (BOOK_DIR / fname).read_text(encoding="utf-8").splitlines():
            if line.startswith("### "):
                cat = re.sub(r"^###\s*第.+?组\s*[·・：:]\s*", "", line).strip()
                cat = re.sub(r"（.*?）", "", cat).strip()
            m = row_re.match(line.strip())
            if m:
                wid, word, phonetic, meaning, sentence, action = [
                    g.strip() for g in m.groups()
                ]
                item: dict = {
                    "id": wid,
                    "word": word,
                    "phonetic": phonetic,
                    "meaning": meaning,
                    "sentence": sentence,
                    "action": action,
                    "tier": tier,
                    "category": cat,
                    "quarter": _quarter_for_word(wid),
                    "assets": {"audio_url": None, "illust_url": None},
                }
                if wid in visuals_map:
                    item["visual"] = visuals_map[wid]
                items.append(item)
    return items


def extract_math_drills() -> list[dict]:
    files = [
        ("30-math-cpa-bonds-within-10.md", "CPA① 数感与 45 组数分合", "3–4.5 岁"),
        ("31-math-cpa-within-20-arithmetic.md", "CPA② 20 以内凑十破十平十", "4.5–6 岁"),
        ("32-math-cpa-geometry-space.md", "CPA③ 空间几何与七巧板", "4–6 岁"),
        ("33-math-cpa-logic-bar-model.md", "CPA④ 等量代换与 Bar Model", "5–6 岁"),
    ]
    drills: list[dict] = []
    seq = 0
    for fname, vol, age in files:
        topic = vol
        in_table = False
        header_seen = False
        for raw_line in (BOOK_DIR / fname).read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line.startswith(("### ", "## ")):
                topic = re.sub(r"^#+\s*", "", line).strip()
                in_table = False
                header_seen = False
                continue
            if not line.startswith("|") or not line.endswith("|"):
                in_table = False
                header_seen = False
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) < 3:
                continue
            if all(re.match(r"^:?-{2,}:?$", c) for c in cols):
                header_seen = True
                in_table = True
                continue
            if not header_seen or not in_table:
                continue
            seq += 1
            prompt = f"{cols[0]} · {cols[1]}" if cols[0] else cols[1]
            detail = " ｜ ".join(c for c in cols[2:] if c)
            drills.append(
                {
                    "id": f"M{seq:03d}",
                    "chapter": fname[:-3],
                    "volume": vol,
                    "age": age,
                    "topic": topic,
                    "prompt": prompt,
                    "detail": detail,
                }
            )
    return drills


def extract_hanzi() -> list[dict]:
    """Extract all 200 pictograph Hanzi (C001–C200) from STAR-44 + visual specs."""
    hanzi: list[dict] = []
    visuals_path = DATA_DIR / "hanzi_visuals.json"
    visuals_map: dict[str, dict] = (
        json.loads(visuals_path.read_text(encoding="utf-8"))
        if visuals_path.exists()
        else {}
    )
    md_path = BOOK_DIR / "44-read-200-pictograph-characters.md"
    text = md_path.read_text(encoding="utf-8")
    current_group = "自然与四季"
    for line in text.splitlines():
        if line.startswith("### "):
            m_g = re.search(r"·\s*([^（(]+)", line)
            if m_g:
                current_group = m_g.group(1).strip()
            continue
        if not line.startswith("| C"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 5 or not re.match(r"^C\d{3}$", cols[0]):
            continue
        item: dict = {
            "id": cols[0],
            "char": cols[1],
            "group": current_group,
            "pictograph": cols[2],
            "words": cols[3],
            "play": cols[4],
        }
        if cols[0] in visuals_map:
            item["visual"] = visuals_map[cols[0]]
        hanzi.append(item)
    return hanzi


def _series_for_chapter(ch_num: int, h1: str) -> str:
    if 55 <= ch_num <= 61:
        return "成长主线经典"
    if ch_num in (62, 63):
        return "冰雪城堡"
    if ch_num == 64:
        return "动物小城"
    if ch_num == 65:
        return "海底星空"
    if ch_num == 66:
        return "星光森林"
    if 67 <= ch_num <= 70:
        return "小哪吒东海"
    if 71 <= ch_num <= 74:
        return "花果山小悟空"
    if 75 <= ch_num <= 78:
        return "中国上古神话"
    if 79 <= ch_num <= 81:
        return "中国节日与生肖"
    if ch_num == 82:
        return "冰雪姐妹与小雪人"
    if ch_num == 83:
        return "魔法奇屋"
    if ch_num == 84:
        return "椰岛海洋之心"
    if ch_num == 85:
        return "高塔星星天灯"
    if ch_num == 86:
        return "脑海情绪控制台"
    if ch_num == 87:
        return "玫瑰书香城堡"
    if ch_num == 88:
        return "玩具悄悄话"
    if ch_num == 89:
        return "草原小狮王"
    if ch_num == 90:
        return "红熊猫冷静屋"
    if ch_num == 91:
        return "大耳朵小飞象"
    if ch_num == 92:
        return "双语生活小英雄"
    return "爸爸与四季古诗"


def _build_theater_bilingual_lines(
    title: str, series: str, goodnight_spell: str, body: str
) -> list[dict]:
    """Build 4 story-matched Chinese-English mini-theater lines for legacy stories."""
    series_pairs = {
        "成长主线经典": [
            (
                "晚安啦想想，我们一起翻开今晚的故事书！",
                "Good night, Xiangxiang! Let's open our storybook together!",
            ),
            (
                "深吸一口气，一步一步慢慢来。",
                "Take a slow breath—step by step, we can do it!",
            ),
            (
                "谢谢你今天这么勇敢又温柔！",
                "Thank you for being so brave and kind today!",
            ),
        ],
        "冰雪城堡": [
            ("欢迎来到亮晶晶的冰雪城堡！", "Welcome to the sparkling Snow Castle!"),
            (
                "雪花轻轻落，别怕犯错，再试一次！",
                "Soft snowflakes fall—mistakes are okay, try again!",
            ),
            ("伸出暖暖的小手，我们手拉手！", "Hold my warm hand, let's walk together!"),
        ],
        "动物小城": [
            (
                "你好呀，动物小城的好朋友们！",
                "Hello, friendly neighbors of Animal Town!",
            ),
            (
                "请排队轮流来，礼貌小侦探最棒！",
                "Wait your turn please—kind detectives are the best!",
            ),
            (
                "我们一起合作，问题马上解决啦！",
                "Let's work as a team and solve it together!",
            ),
        ],
        "海底星空": [
            (
                "咕噜噜，海底世界真奇妙！",
                "Splash and bubble—the ocean world is full of wonder!",
            ),
            (
                "就算唱破音也没关系，勇敢开口就很酷！",
                "Even a squeaky note is okay—singing bravely is super cool!",
            ),
            ("听听海浪轻轻唱晚安歌。", "Listen to the gentle waves singing a lullaby."),
        ],
        "星光森林": [
            (
                "走进星光森林，看看今晚藏着什么小魔法！",
                "Step into the Starlight Forest and discover tonight's magic!",
            ),
            (
                "轻轻摸一摸树叶，倾听大自然的声音。",
                "Touch the green leaves gently and listen to nature.",
            ),
            (
                "好朋友互相分享，快乐变成双倍啦！",
                "Sharing with a friend makes happiness twice as bright!",
            ),
        ],
        "小哪吒东海": [
            (
                "踩上风火轮，一、二、三，勇敢出发！",
                "Step onto the fire wheels—one, two, three, let's go!",
            ),
            (
                "荷花池边数一数，红莲花真漂亮！",
                "Count by the lotus pond—look at the bright red blossoms!",
            ),
            (
                "力量大大的小英雄，也要温柔守护伙伴！",
                "A mighty little hero always protects friends with a kind heart!",
            ),
        ],
        "花果山小悟空": [
            (
                "花果山集合啦！眨眨眼睛找规律！",
                "Gather at Flower-Fruit Mountain! Open your eyes and spot the pattern!",
            ),
            (
                "七十二变真有趣，动动小脑瓜猜一猜！",
                "Magic transformations are fun—use your clever mind to guess!",
            ),
            (
                "跌倒拍拍灰，像小悟空一样笑着跳起来！",
                "Brush off the dust and bounce back up with a big smile!",
            ),
        ],
        "中国上古神话": [
            (
                "好久好久以前，古老的星空藏着奇妙故事。",
                "Long, long ago, the starry sky held wonderful legends.",
            ),
            (
                "一点一点坚持下去，小石子也能搭起彩虹岛！",
                "Keep going bit by bit—tiny stones can build a rainbow island!",
            ),
            (
                "用智慧和善良，把难题变成好玩的魔法！",
                "Use kindness and wisdom to turn big problems into magic!",
            ),
        ],
        "中国节日与生肖": [
            (
                "红灯笼亮起来，全家团圆真开心！",
                "Red lanterns glow bright—family time is the happiest time!",
            ),
            (
                "十二生肖排排站，每个伙伴都特别棒！",
                "All twelve zodiac friends stand proud—everyone is special!",
            ),
            (
                "甜甜月饼、暖暖汤圆，祝你今晚做好梦！",
                "Sweet treats and warm hugs—wishing you the sweetest dreams!",
            ),
        ],
    }
    base = list(series_pairs.get(series, series_pairs["成长主线经典"]))
    # Extract any genuine inline English phrase from the story if present
    en_cands = re.findall(r"\*([A-Za-z][A-Za-z0-9 ,!'?.]{8,64})\*", body)
    spell_en = ""
    spell_zh = ""
    if goodnight_spell:
        parts = re.split(r"[（(]", goodnight_spell, maxsplit=1)
        spell_en = parts[0].strip().strip("*")
        spell_zh = (
            parts[1].rstrip("）)").strip()
            if len(parts) > 1
            else f"《{title}》晚安双语咒语"
        )
    elif en_cands:
        spell_en = en_cands[0].strip()
        spell_zh = f"《{title}》故事里的魔法英文"
    else:
        spell_en = "Sweet dreams, dear Xiangxiang! See you in the morning!"
        spell_zh = "甜甜好梦，亲爱的想想，明天早上见！"

    out = [{"zh": z, "en": e} for z, e in base[:3]]
    out.append({"zh": spell_zh, "en": spell_en})
    return out


def _infer_story_moods(
    title: str, seed: str, series: str, body: str, is_full_bilingual: bool = False
) -> list[str]:
    blob = f"{title} {seed} {series} {body[:500]}"
    moods: list[str] = []
    if is_full_bilingual:
        moods.append("🌍 逐段双语绘本")
    if any(
        k in blob
        for k in (
            "睡",
            "晚安",
            "被子",
            "抱抱",
            "摇篮",
            "安抚",
            "星星灯",
            "安静",
            "小帐篷",
            "月光",
            "天灯",
        )
    ):
        moods.append("🌙 睡前安抚")
    if any(
        k in blob
        for k in (
            "生气",
            "害怕",
            "勇敢",
            "害羞",
            "情绪",
            "哭",
            "冷静",
            "说不",
            "坚持",
            "道歉",
            "共情",
            "自信",
            "破音",
            "慢热",
            "入园",
            "打针",
            "疫苗",
            "牙医",
            "红熊猫",
            "小飞象",
            "火山",
        )
    ):
        moods.append("💛 情绪与勇气")
    if any(
        k in blob
        for k in (
            "数",
            "十格",
            "加减",
            "图形",
            "对称",
            "规律",
            "时间",
            "钟表",
            "天平",
            "七巧板",
            "三角形",
            "分合",
            "凑十",
        )
    ):
        moods.append("🔢 数感思维")
    if any(
        k in blob
        for k in (
            "英语",
            "单词",
            "拼读",
            "字母",
            "冰雪",
            "雪人",
            "美人鱼",
            "动物小城",
            "兔警官",
            "星光森林",
            "魔法奇屋",
            "椰岛",
            "高塔",
            "玫瑰",
            "玩具",
            "小狮王",
            "红熊猫",
            "小飞象",
            "双语",
        )
    ):
        moods.append("🌈 英语与童话")
    if any(
        k in blob
        for k in (
            "哪吒",
            "悟空",
            "盘古",
            "女娲",
            "神农",
            "仓颉",
            "愚公",
            "精卫",
            "大禹",
            "后羿",
            "花木兰",
            "生肖",
            "春节",
            "中秋",
            "端午",
            "神话",
            "马良",
            "嫦娥",
            "九色鹿",
            "古诗",
            "冬至",
            "春分",
        )
    ):
        moods.append("🏮 中国神话")
    if any(
        k in blob
        for k in (
            "刷牙",
            "收玩具",
            "收拾",
            "挑食",
            "蔬菜",
            "排队",
            "运动",
            "跳绳",
            "接力",
            "平衡",
            "感统",
            "跑步",
            "礼貌",
            "分享",
            "高铁",
            "松饼",
            "幼儿园",
            "牙齿",
        )
    ):
        moods.append("🤸 习惯与运动")
    if not moods:
        moods.append("🌙 睡前安抚")
    return moods


def extract_stories() -> list[dict]:
    stories: list[dict] = []
    sid = 0
    for md_path in sorted(BOOK_DIR.glob("[0-9][0-9]-*.md")):
        ch_num = int(md_path.name[:2])
        if not (55 <= ch_num <= 93):
            continue
        stem = md_path.stem
        text = md_path.read_text(encoding="utf-8")
        h1 = text.splitlines()[0]
        series = _series_for_chapter(ch_num, h1)
        chunks = re.split(r"(?m)^(?=## 故事)", text)[1:]
        for st in chunks:
            sid += 1
            m_t = re.search(r"## 故事[一二三四五六]：《([^》]+)》", st)
            title = m_t.group(1) if m_t else f"故事{sid}"
            imgs = re.findall(
                r"!\[[^\]]*\]\((assets/[^)]+\.(?:svg|webp|png|jpg))\)", st
            )

            age_m = re.search(r"适龄[：:]\s*([^｜|\n]+)", st)
            age = age_m.group(1).strip() if age_m else "3–6 岁"
            seed_m = re.search(r"藏在故事里的小种子[：:]\s*([^｜|\n]+)", st)
            seed = seed_m.group(1).strip() if seed_m else series

            # Split story paragraphs around every illustration for multi-act picturebook reading
            raw_paras = [
                p.strip()
                for p in st.split("\n\n")[1:]
                if p.strip() and p.strip() != "---"
            ]
            acts: list[list[dict]] = [[] for _ in range(max(len(imgs), 2))]
            mom_tip = ""
            goodnight_spell = ""
            act_idx = -1
            paired_en_count = 0

            for para in raw_paras:
                if para.startswith(("适龄：", "配套成长主线：")):
                    continue
                if para.startswith("!["):
                    if act_idx + 1 < len(acts):
                        act_idx += 1
                    continue
                if "妈妈演读小贴士" in para or "爸妈演读小提示" in para:
                    mom_tip = re.sub(r"^>\s*", "", para, flags=re.MULTILINE).strip()
                    sp_m = re.search(r"双语晚安咒语[：:]\s*\*([^*]+)\*([^\n]*)", para)
                    if sp_m:
                        goodnight_spell = (sp_m.group(1) + sp_m.group(2)).strip()
                    continue
                cur_bucket = acts[max(act_idx, 0)]
                # Paired English line attached to previous prose paragraph (> 🔤 *...*)
                m_en = re.match(r"^>\s*🔤\s*\*([^*]+)\*\s*$", para)
                if m_en:
                    if cur_bucket and cur_bucket[-1].get("type") == "text":
                        cur_bucket[-1]["en"] = m_en.group(1).strip()
                        paired_en_count += 1
                    continue

                cleaned = re.sub(r"^>\s*", "", para, flags=re.MULTILINE).strip()
                is_pause = "停下来问想想" in cleaned
                entry = {"type": "pause" if is_pause else "text", "text": cleaned}
                cur_bucket.append(entry)

            mid_act = len(acts) // 2
            part1: list[dict] = [e for bucket in acts[:mid_act] for e in bucket]
            part2: list[dict] = [e for bucket in acts[mid_act:] for e in bucket]

            # Fallback split if somehow part2 empty
            if not part2 and len(part1) >= 4:
                mid = len(part1) // 2
                part2 = part1[mid:]
                part1 = part1[:mid]
                acts = [part1, part2]

            story_id = f"S{sid:03d}"
            # Merge paragraph-by-paragraph English translations from data/bilingual_en/<stem>.json
            if paired_en_count == 0:
                bi_path = DATA_DIR / "bilingual_en" / f"{stem}.json"
                if bi_path.exists():
                    bi_map = json.loads(bi_path.read_text(encoding="utf-8"))
                    en_list = bi_map.get(story_id, [])
                    text_entries = [
                        e for e in (part1 + part2) if e.get("type") == "text"
                    ]
                    if len(en_list) == len(text_entries) and en_list:
                        for entry, en_txt in zip(text_entries, en_list):
                            entry["en"] = en_txt.strip()
                        paired_en_count = len(en_list)

            is_full_bilingual = paired_en_count >= 4
            bilingual_lines = (
                []
                if is_full_bilingual
                else _build_theater_bilingual_lines(title, series, goodnight_spell, st)
            )
            moods = _infer_story_moods(
                title, seed, series, st, is_full_bilingual=is_full_bilingual
            )
            stories.append(
                {
                    "id": story_id,
                    "chapter_code": f"STAR-{ch_num:02d}",
                    "chapter_slug": stem,
                    "title": title,
                    "series": series,
                    "bilingual_mode": "full" if is_full_bilingual else "theater",
                    "bilingual_lines": bilingual_lines,
                    "moods": moods,
                    "age": age,
                    "seed": seed,
                    "illustrations": imgs,
                    "acts": acts,
                    "part1": part1,
                    "part2": part2,
                    "mom_tip": mom_tip,
                    "goodnight_spell": goodnight_spell,
                    "assets": {"audio_url": None, "ai_illust_urls": []},
                }
            )
    return stories


def render_outputs() -> dict[Path, str]:
    vocab = extract_vocab()
    drills = extract_math_drills()
    stories = extract_stories()
    hanzi = extract_hanzi()

    assert len(vocab) == 600, f"Expected 600 vocab words, got {len(vocab)}"
    valid_kinds = {"color", "number", "shape", "space", "time", "scene"}
    for w in vocab:
        vis = w.get("visual")
        assert isinstance(vis, dict) and vis.get("kind") in valid_kinds, (
            f"Vocab {w['id']} {w['word']} is missing a valid visual illustration spec!"
        )
        assert not w["category"].startswith("#"), (
            f"Vocab {w['id']} has unstripped markdown heading in category: {w['category']}"
        )
    assert len(stories) == 120, f"Expected 120 stories, got {len(stories)}"
    assert len(hanzi) == 200, f"Expected 200 pictograph Hanzi, got {len(hanzi)}"
    assert len(drills) >= 40, f"Expected >=40 CPA math drills, got {len(drills)}"
    for h in hanzi:
        hvis = h.get("visual")
        assert isinstance(hvis, dict) and hvis.get("kind") in valid_kinds, (
            f"Hanzi {h['id']} {h['char']} is missing a valid visual pictograph spec!"
        )
    for st in stories:
        assert len(st["illustrations"]) >= 2, (
            f"Story {st['id']} {st['title']} has <2 illustrations!"
        )
        assert st["bilingual_mode"] == "full", (
            f"Story {st['id']} {st['title']} is missing full paragraph-by-paragraph English!"
        )
        missing_en = [
            e
            for e in (st["part1"] + st["part2"])
            if e.get("type") == "text" and not e.get("en")
        ]
        assert not missing_en, (
            f"Story {st['id']} {st['title']} has {len(missing_en)} prose paragraphs missing English!"
        )

    cur_json = (
        json.dumps(
            {"version": "4.0", "quarters": CURRICULUM}, ensure_ascii=False, indent=2
        )
        + "\n"
    )
    voc_json = (
        json.dumps(
            {"version": "4.0", "count": len(vocab), "words": vocab},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    mat_json = (
        json.dumps(
            {"version": "4.0", "count": len(drills), "drills": drills},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    sto_json = (
        json.dumps(
            {"version": "4.0", "count": len(stories), "stories": stories},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    han_json = (
        json.dumps(
            {"version": "4.0", "count": len(hanzi), "hanzi": hanzi},
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )

    svg_assets = [
        f"../assets/{p.name}" for p in sorted((BOOK_DIR / "assets").glob("*.svg"))
    ] + [
        f"../assets/stories/{p.name}"
        for p in sorted((BOOK_DIR / "assets" / "stories").glob("*.webp"))
    ]
    assert len(svg_assets) >= 390, f"Expected >=390 SVG assets, got {len(svg_assets)}"

    cur_js = (
        "// Auto-generated from data/curriculum.json via tools/sync_data.py — do not hand-edit.\n"
        f"window.CURRICULUM_DATA = {json.dumps(CURRICULUM, ensure_ascii=False)};\n"
        f"window.BOOK_SVG_ASSETS = {json.dumps(svg_assets, ensure_ascii=False)};\n"
    )
    voc_js = (
        "// Auto-generated from data/vocab_600.json via tools/sync_data.py — do not hand-edit.\n"
        f"window.VOCAB_600 = {json.dumps(vocab, ensure_ascii=False)};\n"
    )
    story_body_keys = {
        "acts",
        "part1",
        "part2",
        "bilingual_lines",
        "mom_tip",
        "goodnight_spell",
    }
    chunk_size = 20
    stories_index = []
    chunk_outputs: dict[Path, str] = {}
    chunk_files: list[str] = []
    for idx in range(0, len(stories), chunk_size):
        chunk_no = idx // chunk_size + 1
        fname = f"stories-{chunk_no:02d}.json"
        chunk_files.append(f"./chunks/{fname}")
        chunk_map: dict[str, dict] = {}
        for st in stories[idx : idx + chunk_size]:
            meta_row = {k: v for k, v in st.items() if k not in story_body_keys}
            meta_row["chunk"] = fname
            stories_index.append(meta_row)
            chunk_map[st["id"]] = {k: v for k, v in st.items() if k in story_body_keys}
        chunk_outputs[PG_DIR / "chunks" / fname] = (
            json.dumps(chunk_map, ensure_ascii=False, separators=(",", ":")) + "\n"
        )

    sto_js = (
        "// Auto-generated from data/stories.json via tools/sync_data.py — do not hand-edit.\n"
        f"window.STORIES_120 = {json.dumps(stories, ensure_ascii=False)};\n"
        "window.STORIES_82 = window.STORIES_120;\n"
    )
    sto_index_js = (
        "// Auto-generated lightweight story index via tools/sync_data.py — do not hand-edit.\n"
        f"window.STORIES_120 = {json.dumps(stories_index, ensure_ascii=False, separators=(',', ':'))};\n"
        "window.STORIES_82 = window.STORIES_120;\n"
        f"window.STORY_CHUNK_FILES = {json.dumps(chunk_files, ensure_ascii=False)};\n"
    )
    han_js = (
        "// Auto-generated from data/hanzi_200.json via tools/sync_data.py — do not hand-edit.\n"
        f"window.HANZI_200 = {json.dumps(hanzi, ensure_ascii=False)};\n"
    )

    return {
        DATA_DIR / "curriculum.json": cur_json,
        DATA_DIR / "vocab_600.json": voc_json,
        DATA_DIR / "math_drills.json": mat_json,
        DATA_DIR / "stories.json": sto_json,
        DATA_DIR / "hanzi_200.json": han_json,
        PG_DIR / "curriculum.js": cur_js,
        PG_DIR / "vocab.js": voc_js,
        PG_DIR / "stories.js": sto_js,
        PG_DIR / "stories-index.js": sto_index_js,
        PG_DIR / "hanzi.js": han_js,
        **chunk_outputs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync or check SSOT data/ and playground/ bundles."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail if committed files differ from generated output",
    )
    args = parser.parse_args(argv)

    outputs = render_outputs()
    if args.check:
        stale = []
        for path, content in outputs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path.relative_to(ROOT)))
        if stale:
            print(
                "sync_data --check FAILED; run `python3 tools/sync_data.py`. Stale:",
                ", ".join(stale),
                file=sys.stderr,
            )
            return 1
        print(f"sync_data: OK ({len(outputs)} SSOT data/playground files in sync).")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"sync_data: generated {len(outputs)} SSOT files cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
