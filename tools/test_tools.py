"""Unit tests for storybook SVG engine and book checker."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import build_audio
import story_sketch


class StorySketchTest(unittest.TestCase):
    def test_story_scene_renders_and_passes_lint(self) -> None:
        spec = {
            "type": "story_scene",
            "title": "想想和冰雪小公主点亮第一颗星星灯",
            "subtitle": "3 岁睡前故事：魔法城堡与哪吒的初遇",
            "backdrop": "snow_castle",
            "characters": [
                {"kind": "xiangxiang", "label": "想想"},
                {"kind": "snow_princess", "label": "冰雪小公主"},
                {"kind": "nezha", "label": "小哪吒"},
            ],
            "bubbles": [
                {
                    "speaker": "冰雪小公主",
                    "text": "Hello, Xiangxiang! 一起点亮雪花灯吧！",
                    "tone": "blue",
                },
                {
                    "speaker": "小哪吒",
                    "text": "踩上风火轮，数一二三出发！",
                    "tone": "coral",
                },
            ],
            "story_prompt": "如果想想也有一根星星棒，你想把客厅变成什么魔法屋？",
            "english_egg": "Star, star, shine so bright!（小星星，亮晶晶！）",
        }
        svg1 = story_sketch.render_storybook_svg(spec, "test/01")
        svg2 = story_sketch.render_storybook_svg(spec, "test/01")
        self.assertEqual(svg1, svg2)
        self.assertEqual(story_sketch.lint_svg(svg1), [])

    def test_activity_cards_render_and_passes_lint(self) -> None:
        spec = {
            "type": "activity_cards",
            "title": "周末不用买玩具：三个 10 分钟客厅魔法游戏",
            "subtitle": "用抱枕、绘本和纸杯就能玩起来",
            "cards": [
                {
                    "title": "枕头山平衡桥",
                    "age": "2.5–4 岁",
                    "tone": "coral",
                    "icon": "star",
                    "props": "4 个客厅抱枕",
                    "play": "把抱枕排成一条小河石桥，想想踩着石头过河去给小熊送故事书。",
                    "relay": "爸爸护驾 · 妈妈当加油裁判",
                },
                {
                    "title": "雪花颜色寻宝",
                    "age": "3–5 岁",
                    "tone": "blue",
                    "icon": "book",
                    "props": "彩色便签纸",
                    "play": "妈妈喊颜色英文，想想跑去摸家里对应颜色的小东西并大声复述。",
                    "relay": "妈妈出题 · 爸爸当小助手",
                },
                {
                    "title": "睡前角色配音秀",
                    "age": "3–6 岁",
                    "tone": "green",
                    "icon": "music",
                    "props": "任意一本绘本",
                    "play": "爸爸配大嗓门角色，妈妈配温柔旁白，想想负责喊出魔法咒语。",
                    "relay": "全家轮流演，每晚 10 分钟",
                },
            ],
            "pocket_phrase": "Your turn! / One, two, three, jump! / Let's read together!",
        }
        svg = story_sketch.render_storybook_svg(spec, "test/02")
        self.assertEqual(story_sketch.lint_svg(svg), [])

    def test_v4_backdrops_characters_and_props(self) -> None:
        for backdrop, char_kind, prop in (
            ("starlight_bed", "mom", "hearts"),
            ("lantern_festival", "zodiac_mouse", "sparkles"),
            ("ancient_sky", "pangu_giant", "music_notes"),
            ("bamboo_garden", "nine_deer", "flowers"),
            ("magic_kitchen", "jingwei_bird", "bubbles"),
        ):
            spec = {
                "type": "story_scene",
                "title": f"第二幕 · {backdrop}",
                "subtitle": "V4 新手绘场景校验",
                "backdrop": backdrop,
                "props": [prop],
                "characters": [
                    {"kind": "xiangxiang", "label": "想想"},
                    {"kind": char_kind, "label": "伙伴"},
                ],
                "bubbles": [
                    {
                        "speaker": "想想",
                        "text": "晚安啦，明天继续一起探险！",
                        "tone": "coral",
                    }
                ],
                "story_prompt": "今晚最喜欢画面里的哪个魔法瞬间呀？",
                "english_egg": "Sweet dreams, Xiangxiang!",
            }
            svg = story_sketch.render_storybook_svg(spec, f"v4/{backdrop}")
            self.assertEqual(story_sketch.lint_svg(svg), [])

    def test_cozy_closeup_and_comic_two_panel_layouts(self) -> None:
        for layout in ("cozy_closeup", "comic_two_panel"):
            spec = {
                "type": "story_scene",
                "layout": layout,
                "title": f"第二幕 · {layout}",
                "subtitle": "双构图绘本插画校验",
                "backdrop": "starlight_bed",
                "characters": [
                    {"kind": "xiangxiang", "label": "想想"},
                    {"kind": "mom", "label": "想想妈妈"},
                ],
                "bubbles": [
                    {
                        "speaker": "想想",
                        "text": "妈妈，我们明天继续读！",
                        "tone": "coral",
                    },
                    {
                        "speaker": "想想妈妈",
                        "text": "好呀，晚安好梦！",
                        "tone": "purple",
                    },
                ],
                "story_prompt": "今晚最喜欢画面里的哪个小瞬间呀？",
                "english_egg": "Good night, little star!",
            }
            svg = story_sketch.render_storybook_svg(spec, f"layout/{layout}")
            self.assertEqual(story_sketch.lint_svg(svg), [])

    def test_disney_bilingual_backdrops_and_characters(self) -> None:
        for backdrop, char_kind in (
            ("tropical_island", "ocean_girl"),
            ("rose_castle", "teacup"),
            ("savanna_sunset", "lion_cub"),
            ("lantern_sky", "snowman"),
            ("rainbow_forest", "red_panda"),
            ("starlight_bed", "flying_elephant"),
            ("cozy_tent", "dad"),
        ):
            spec = {
                "type": "story_scene",
                "title": f"双语绘本 · {char_kind}",
                "subtitle": "迪士尼童话致敬新角色与场景校验",
                "backdrop": backdrop,
                "characters": [
                    {"kind": "xiangxiang", "label": "想想"},
                    {"kind": char_kind, "label": "新伙伴"},
                ],
                "bubbles": [
                    {
                        "speaker": "想想",
                        "text": "Hello! Let's play together!",
                        "tone": "coral",
                    }
                ],
                "story_prompt": "今晚最想和哪位童话新伙伴去探险呀？",
                "english_egg": "Sweet dreams, brave little star!",
            }
            svg = story_sketch.render_storybook_svg(spec, f"disney/{char_kind}")
            self.assertEqual(story_sketch.lint_svg(svg), [])

    def test_all_character_kinds_distinct_and_anatomy_intact(self) -> None:
        all_kinds = [
            "xiangxiang",
            "mom",
            "dad",
            "mom_dad",
            "snow_princess",
            "nezha",
            "wukong",
            "nuwa",
            "mulan",
            "change",
            "rabbit_detective",
            "rabbit",
            "zodiac_trio",
            "little_dragon",
            "mermaid",
            "maliang",
            "nine_deer",
            "zodiac_mouse",
            "pangu_giant",
            "jingwei_bird",
            "little_fox",
            "snowman",
            "ocean_girl",
            "lion_cub",
            "red_panda",
            "flying_elephant",
            "teacup",
            "bear_pudding",
            "pudding_bear",
        ]
        rendered: dict[str, str] = {}
        for kind in all_kinds:
            rendered[kind] = "\n".join(
                story_sketch._draw_character(kind, 200, 300, kind)
            )
            spec = {
                "type": "story_scene",
                "title": f"角色验收 · {kind}",
                "subtitle": "全角色回归校验",
                "backdrop": "snow_castle",
                "characters": [{"kind": kind, "label": kind}],
                "bubbles": [{"speaker": kind, "text": "晚安好梦！", "tone": "coral"}],
                "story_prompt": "今晚最喜欢哪位伙伴呀？",
                "english_egg": "Good night!",
            }
            svg = story_sketch.render_storybook_svg(spec, f"char/{kind}")
            self.assertEqual(story_sketch.lint_svg(svg), [])

        # Rabbit and zodiac_trio must not fall back to bear
        self.assertNotEqual(
            rendered["rabbit"].replace("rabbit", "X"),
            rendered["bear_pudding"].replace("bear_pudding", "X"),
        )
        self.assertNotEqual(
            rendered["zodiac_trio"].replace("zodiac_trio", "X"),
            rendered["bear_pudding"].replace("bear_pudding", "X"),
        )
        # Xiangxiang and Mom must keep unified little-books coordinate transforms
        self.assertIn(
            'transform="translate(0,-66) scale(0.42)"', rendered["xiangxiang"]
        )
        self.assertIn('transform="translate(0,-72) scale(0.405)"', rendered["mom"])
        # Snow castle left tower window must stay inside frame (x > 20)
        bg = "\n".join(
            story_sketch._draw_backdrop(
                "snow_castle", 36, 98, 1028, 356, story_sketch._rng("t", "bg")
            )
        )
        self.assertNotIn('x="21.0"', bg)
        self.assertIn('x="120.0"', bg)


class BuildAudioTest(unittest.TestCase):
    def test_audio_jobs_counts_and_voices(self) -> None:
        v_jobs = build_audio.build_vocab_jobs()
        h_jobs = build_audio.build_hanzi_jobs()
        p_jobs = build_audio.build_phrase_jobs()
        self.assertEqual(len(v_jobs), 1200)
        self.assertEqual(len(h_jobs), 200)
        self.assertEqual(len(p_jobs), len(build_audio.FIXED_PHRASES))
        self.assertTrue(all(j.voice == build_audio.EN_VOICE for j in v_jobs))
        self.assertTrue(all(j.voice == build_audio.ZH_VOICE for j in h_jobs))
        self.assertTrue(all(j.voice == build_audio.ZH_VOICE for j in p_jobs))
        self.assertEqual(build_audio.clean_en_text("Hello!（你好）"), "Hello!")

    def test_story_script_extraction_nonempty(self) -> None:
        s_jobs = build_audio.build_story_jobs(Path("/tmp/nonexistent"), "both", limit=3)
        self.assertEqual(len(s_jobs), 6)
        for job in s_jobs:
            self.assertGreater(len(job.text), 20)


if __name__ == "__main__":
    unittest.main()
