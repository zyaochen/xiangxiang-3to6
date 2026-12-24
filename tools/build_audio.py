#!/usr/bin/env python3
"""Deterministic Neural TTS audio builder and manifest checker for xiangxiang-3to6.

Synthesizes gentle, warm, mom-like narration MP3s via Microsoft Edge Neural TTS
(edge-tts, zero API key required, 24 kHz 48 kbps mono MP3):
  - Chinese voice : zh-CN-XiaoxiaoNeural (gentle bedtime storytelling cadence)
  - English voice : en-US-JennyNeural    (warm, clear American female voice)

Scopes:
  - vocab   : 600 English words + example sentences (playground/audio/vocab/W001.mp3 & W001_w.mp3)
  - hanzi   : 200 pictograph Chinese characters     (playground/audio/hanzi/C001.mp3)
  - phrases : fixed gentle encouragement/breathing cues (playground/audio/phrases/*.mp3)
  - stories : 120 bedtime stories ZH + EN narration (written to --stories-dir, hosted via Release)

Usage:
  /tmp/tts-venv/bin/python tools/build_audio.py --scope core      # vocab + hanzi + phrases + manifest
  /tmp/tts-venv/bin/python tools/build_audio.py --scope stories --stories-dir /tmp/xx3to6-stories-audio
  python3 tools/build_audio.py --check                            # CI check (no edge-tts needed)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PG_DIR = ROOT / "playground"
AUDIO_DIR = PG_DIR / "audio"
MANIFEST_PATH = PG_DIR / "audio-manifest.js"

ZH_VOICE = "zh-CN-XiaoxiaoNeural"
ZH_RATE = "-10%"
ZH_PITCH = "+2Hz"

STORY_ZH_RATE = "-14%"
STORY_ZH_PITCH = "+1Hz"

EN_VOICE = "en-US-JennyNeural"
EN_RATE = "-8%"
EN_PITCH = "+0Hz"

STORY_EN_RATE = "-12%"
STORY_EN_PITCH = "+0Hz"

FIXED_PHRASES: dict[str, tuple[str, str, str, str]] = {
    "praise_trace": ("哇！想想画得太棒啦！", ZH_VOICE, ZH_RATE, ZH_PITCH),
    "breath_inhale": ("慢慢吸气，闻一闻草莓花香。", ZH_VOICE, "-14%", ZH_PITCH),
    "breath_exhale": ("慢慢呼气，吹出彩色大泡泡。", ZH_VOICE, "-14%", ZH_PITCH),
    "breath_done": ("太棒啦，三轮泡泡吹完啦，抱一抱！", ZH_VOICE, ZH_RATE, ZH_PITCH),
}

_EMOJI_RE = re.compile(
    "[\U0001f300-\U0001f9ff\U0001fa70-\U0001faff☀-➿]+",
    flags=re.UNICODE,
)


@dataclass(frozen=True)
class AudioJob:
    rel_key: str
    out_path: Path
    text: str
    voice: str
    rate: str
    pitch: str


def clean_en_text(raw: str) -> str:
    """Strip parenthetical Chinese glosses and stray markdown/emoji from English text."""
    text = raw.split("（")[0].split("(")[0]
    text = _EMOJI_RE.sub("", text)
    text = re.sub(r"[*_`#]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def clean_zh_text(raw: str) -> str:
    """Normalize Chinese narration text for smooth neural TTS delivery."""
    text = _EMOJI_RE.sub("", raw)
    text = re.sub(r"[*_`#]+", "", text)
    text = text.replace("·", "，")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_vocab_jobs(audio_dir: Path = AUDIO_DIR) -> list[AudioJob]:
    data = json.loads((DATA_DIR / "vocab_600.json").read_text(encoding="utf-8"))
    jobs: list[AudioJob] = []
    for item in data["words"]:
        wid = item["id"]
        word = clean_en_text(item["word"])
        sent = clean_en_text(item["sentence"])
        full = f"{word}. {sent}" if sent else word
        jobs.append(
            AudioJob(
                rel_key=f"vocab/{wid}",
                out_path=audio_dir / "vocab" / f"{wid}.mp3",
                text=full,
                voice=EN_VOICE,
                rate=EN_RATE,
                pitch=EN_PITCH,
            )
        )
        jobs.append(
            AudioJob(
                rel_key=f"vocab/{wid}_w",
                out_path=audio_dir / "vocab" / f"{wid}_w.mp3",
                text=word,
                voice=EN_VOICE,
                rate="-10%",
                pitch=EN_PITCH,
            )
        )
    return jobs


def build_hanzi_jobs(audio_dir: Path = AUDIO_DIR) -> list[AudioJob]:
    data = json.loads((DATA_DIR / "hanzi_200.json").read_text(encoding="utf-8"))
    jobs: list[AudioJob] = []
    for item in data["hanzi"]:
        cid = item["id"]
        words = item["words"].replace("·", "，")
        text = clean_zh_text(f"{item['char']}。{words}。{item['pictograph']}。")
        jobs.append(
            AudioJob(
                rel_key=f"hanzi/{cid}",
                out_path=audio_dir / "hanzi" / f"{cid}.mp3",
                text=text,
                voice=ZH_VOICE,
                rate=ZH_RATE,
                pitch=ZH_PITCH,
            )
        )
    return jobs


def build_phrase_jobs(audio_dir: Path = AUDIO_DIR) -> list[AudioJob]:
    jobs: list[AudioJob] = []
    for key, (text, voice, rate, pitch) in sorted(FIXED_PHRASES.items()):
        jobs.append(
            AudioJob(
                rel_key=f"phrases/{key}",
                out_path=audio_dir / "phrases" / f"{key}.mp3",
                text=text,
                voice=voice,
                rate=rate,
                pitch=pitch,
            )
        )
    return jobs


def extract_story_scripts(story: dict) -> tuple[str, str]:
    """Return (zh_script, en_script) for a story entry in data/stories.json."""
    zh_parts: list[str] = [f"今晚的故事叫，{clean_zh_text(story['title'])}。"]
    en_parts: list[str] = []
    for section in ("part1", "part2"):
        for block in story.get(section, []):
            if not isinstance(block, dict):
                continue
            btype = block.get("type", "text")
            if btype not in ("text", "quote"):
                continue
            zh = clean_zh_text(block.get("text", ""))
            if zh:
                zh_parts.append(zh)
            en = clean_en_text(block.get("en", ""))
            if en:
                en_parts.append(en)
    spell = story.get("goodnight_spell", "")
    if spell:
        en_spell = clean_en_text(spell)
        if en_spell:
            en_parts.append(en_spell)
    return "\n".join(zh_parts), " ".join(en_parts)


def build_story_jobs(
    stories_dir: Path,
    lang: str = "both",
    limit: int | None = None,
) -> list[AudioJob]:
    data = json.loads((DATA_DIR / "stories.json").read_text(encoding="utf-8"))
    stories = data["stories"][:limit] if limit else data["stories"]
    jobs: list[AudioJob] = []
    for st in stories:
        sid = st["id"]
        zh_text, en_text = extract_story_scripts(st)
        if lang in ("zh", "both") and zh_text:
            jobs.append(
                AudioJob(
                    rel_key=f"stories/{sid}_zh",
                    out_path=stories_dir / f"{sid}_zh.mp3",
                    text=zh_text,
                    voice=ZH_VOICE,
                    rate=STORY_ZH_RATE,
                    pitch=STORY_ZH_PITCH,
                )
            )
        if lang in ("en", "both") and en_text:
            jobs.append(
                AudioJob(
                    rel_key=f"stories/{sid}_en",
                    out_path=stories_dir / f"{sid}_en.mp3",
                    text=en_text,
                    voice=EN_VOICE,
                    rate=STORY_EN_RATE,
                    pitch=STORY_EN_PITCH,
                )
            )
    return jobs


async def _synthesize_one(
    job: AudioJob,
    sem: asyncio.Semaphore,
    *,
    force: bool = False,
    retries: int = 4,
) -> tuple[str, bool]:
    import edge_tts

    if not force and job.out_path.exists() and job.out_path.stat().st_size > 512:
        return job.rel_key, False

    job.out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = job.out_path.with_suffix(".mp3.tmp")
    last_err: Exception | None = None
    async with sem:
        for attempt in range(retries):
            try:
                comm = edge_tts.Communicate(
                    job.text, job.voice, rate=job.rate, pitch=job.pitch
                )
                await comm.save(str(tmp_path))
                if tmp_path.exists() and tmp_path.stat().st_size > 512:
                    tmp_path.replace(job.out_path)
                    return job.rel_key, True
                last_err = RuntimeError(f"empty audio output for {job.rel_key}")
            except Exception as exc:  # noqa: BLE001
                last_err = exc
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            await asyncio.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"failed to synthesize {job.rel_key}: {last_err}")


async def run_jobs(
    jobs: list[AudioJob], *, concurrency: int = 8, force: bool = False
) -> tuple[int, int]:
    sem = asyncio.Semaphore(concurrency)
    built = 0
    skipped = 0
    tasks = [asyncio.create_task(_synthesize_one(j, sem, force=force)) for j in jobs]
    total = len(tasks)
    for idx, coro in enumerate(asyncio.as_completed(tasks), 1):
        _, did_build = await coro
        if did_build:
            built += 1
        else:
            skipped += 1
        if idx % 50 == 0 or idx == total:
            print(
                f"build_audio: {idx}/{total} done (built={built}, skipped={skipped})",
                flush=True,
            )
    return built, skipped


def render_manifest_js(
    *,
    audio_dir: Path = AUDIO_DIR,
    story_base: str = "",
    story_zh_ids: list[str] | None = None,
    story_en_ids: list[str] | None = None,
) -> str:
    """Build deterministic playground/audio-manifest.js from local audio files + story config."""
    vocab_ids = sorted(
        p.stem
        for p in (audio_dir / "vocab").glob("W*.mp3")
        if not p.stem.endswith("_w") and p.stat().st_size > 512
    )
    vocab_word_ids = sorted(
        p.stem[:-2]
        for p in (audio_dir / "vocab").glob("W*_w.mp3")
        if p.stat().st_size > 512
    )
    hanzi_ids = sorted(
        p.stem for p in (audio_dir / "hanzi").glob("C*.mp3") if p.stat().st_size > 512
    )
    phrase_keys = sorted(
        p.stem for p in (audio_dir / "phrases").glob("*.mp3") if p.stat().st_size > 512
    )
    payload = {
        "version": 1,
        "voices": {"zh": ZH_VOICE, "en": EN_VOICE},
        "base": "./audio/",
        "vocab": vocab_ids,
        "vocabWord": vocab_word_ids,
        "hanzi": hanzi_ids,
        "phrases": phrase_keys,
        "storyBase": story_base,
        "storyZh": sorted(story_zh_ids or []),
        "storyEn": sorted(story_en_ids or []),
    }
    return (
        "// Auto-generated by tools/build_audio.py — do not hand-edit.\n"
        f"window.XX_AUDIO_MANIFEST = {json.dumps(payload, ensure_ascii=False, separators=(',', ':'))};\n"
    )


def parse_existing_story_config(
    manifest_path: Path = MANIFEST_PATH,
) -> tuple[str, list[str], list[str]]:
    if not manifest_path.exists():
        return "", [], []
    raw = manifest_path.read_text(encoding="utf-8")
    m = re.search(r"window\.XX_AUDIO_MANIFEST\s*=\s*(\{.*\});", raw, flags=re.DOTALL)
    if not m:
        return "", [], []
    obj = json.loads(m.group(1))
    return (
        str(obj.get("storyBase", "")),
        list(obj.get("storyZh", [])),
        list(obj.get("storyEn", [])),
    )


def check_manifest(
    manifest_path: Path = MANIFEST_PATH, audio_dir: Path = AUDIO_DIR
) -> list[str]:
    errors: list[str] = []
    if not manifest_path.exists():
        return [f"missing manifest: {manifest_path.relative_to(ROOT)}"]
    story_base, story_zh, story_en = parse_existing_story_config(manifest_path)
    expected = render_manifest_js(
        audio_dir=audio_dir,
        story_base=story_base,
        story_zh_ids=story_zh,
        story_en_ids=story_en,
    )
    actual = manifest_path.read_text(encoding="utf-8")
    if actual != expected:
        errors.append(
            f"DRIFT {manifest_path.relative_to(ROOT)} does not match files under playground/audio/"
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check Neural TTS MP3s.")
    parser.add_argument(
        "--scope",
        choices=("core", "vocab", "hanzi", "phrases", "stories", "manifest"),
        default="core",
    )
    parser.add_argument(
        "--stories-dir", type=Path, default=Path("/tmp/xx3to6-stories-audio")
    )
    parser.add_argument("--story-lang", choices=("zh", "en", "both"), default="both")
    parser.add_argument("--story-base", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.check:
        errs = check_manifest()
        if errs:
            for e in errs:
                print(f"FAIL {e}", file=sys.stderr)
            return 1
        sb, sz, se = parse_existing_story_config()
        v_cnt = len(list((AUDIO_DIR / "vocab").glob("W*.mp3")))
        h_cnt = len(list((AUDIO_DIR / "hanzi").glob("C*.mp3")))
        p_cnt = len(list((AUDIO_DIR / "phrases").glob("*.mp3")))
        print(
            f"build_audio: verified manifest cleanly "
            f"(vocab={v_cnt}, hanzi={h_cnt}, phrases={p_cnt}, storyZh={len(sz)}, storyEn={len(se)}, storyBase={'set' if sb else 'none'})."
        )
        return 0

    jobs: list[AudioJob] = []
    if args.scope in ("core", "vocab"):
        jobs.extend(build_vocab_jobs())
    if args.scope in ("core", "hanzi"):
        jobs.extend(build_hanzi_jobs())
    if args.scope in ("core", "phrases"):
        jobs.extend(build_phrase_jobs())
    if args.scope == "stories":
        jobs.extend(build_story_jobs(args.stories_dir, args.story_lang, args.limit))

    if jobs:
        asyncio.run(run_jobs(jobs, concurrency=args.concurrency, force=args.force))

    story_base, story_zh, story_en = parse_existing_story_config()
    if args.story_base is not None:
        story_base = args.story_base
    if args.scope in ("stories", "manifest") and args.stories_dir.exists():
        story_zh = sorted(
            p.stem[:-3]
            for p in args.stories_dir.glob("S*_zh.mp3")
            if p.stat().st_size > 512
        )
        story_en = sorted(
            p.stem[:-3]
            for p in args.stories_dir.glob("S*_en.mp3")
            if p.stat().st_size > 512
        )

    MANIFEST_PATH.write_text(
        render_manifest_js(
            audio_dir=AUDIO_DIR,
            story_base=story_base,
            story_zh_ids=story_zh,
            story_en_ids=story_en,
        ),
        encoding="utf-8",
    )
    print(f"build_audio: wrote {MANIFEST_PATH.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
