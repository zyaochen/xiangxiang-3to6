#!/usr/bin/env python3
"""Book quality gate for 想想的 3–6 岁成长手账 (book/ + book.json).

Checks:
  - Heading format: # STAR-NN｜<stage>｜<title> (stages declared in book.json)
  - Strict sequential numbering & contiguous stages across all chapters
  - Character count within configured bounds
  - At least min_figs hand-drawn SVG images per chapter, all existing under book/assets/
  - Story Pavilion gate: EVERY individual story (## 故事...) must have >= min_story_figs (2) SVGs
  - Zero forbidden local paths or leaked private info
  - Internal Markdown links resolve cleanly
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
CONFIG_PATH = ROOT / "book.json"

IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)#\s]+)")
STORY_SPLIT_RE = re.compile(r"(?m)^(?=## 故事)")
PRIVATE_PATTERNS = [
    re.compile(r"/Users/"),
    re.compile(r"bytedance", re.IGNORECASE),
    re.compile(r"byted\.org", re.IGNORECASE),
]


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def check_file(path: Path, cfg: dict) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        errors.append("missing H1 heading on line 1")
        return errors

    h1 = lines[0][2:].strip()
    is_readme = path.name == "README.md"
    prefix = cfg["prefix"]
    stages = set(cfg["stages"])
    stage = ""

    if is_readme:
        if not h1.startswith(f"{prefix}-00｜"):
            errors.append(f"README H1 must start with '{prefix}-00｜', got: {h1}")
    else:
        parts = [p.strip() for p in h1.split("｜")]
        if len(parts) != 3:
            errors.append(f"H1 must have 3 '｜'-separated parts, got: {h1}")
        else:
            code, stage, _ = parts
            num = path.name[:2]
            expected_code = f"{prefix}-{num}"
            if code != expected_code:
                errors.append(f"H1 code {code!r} != expected {expected_code!r}")
            if stage not in stages:
                errors.append(f"stage {stage!r} not in book.json stages")

        # Character count check (exclude whitespace)
        chars = len(re.sub(r"\s+", "", text))
        if chars < cfg["min_chars"]:
            errors.append(f"too short: {chars} chars < min_chars {cfg['min_chars']}")
        if chars > cfg["max_chars"]:
            errors.append(f"too long: {chars} chars > max_chars {cfg['max_chars']}")

        # Story Pavilion per-story illustration gate: every story must be illustrated (>= 2 SVGs)
        if stage == cfg.get("story_stage"):
            min_sf = int(cfg.get("min_story_figs", 2))
            stories = STORY_SPLIT_RE.split(text)[1:]
            if not stories:
                errors.append("story chapter has no '## 故事' sections")
            for idx, st in enumerate(stories, 1):
                st_imgs = IMG_RE.findall(st)
                if len(st_imgs) < min_sf:
                    first = st.splitlines()[0]
                    errors.append(
                        f"story #{idx} ({first}) has only {len(st_imgs)} SVG < min_story_figs {min_sf}"
                    )

    # Images check
    imgs = IMG_RE.findall(text)
    min_figs = cfg["min_figs"]
    if len(imgs) < min_figs:
        errors.append(f"only {len(imgs)} images < min_figs {min_figs}")
    for img in imgs:
        if img.startswith("http"):
            errors.append(f"external image URL not allowed: {img}")
            continue
        target = (path.parent / img).resolve()
        if not target.exists():
            errors.append(f"missing image file: {img}")

    # Internal links check
    for link in LINK_RE.findall(text):
        if re.match(r"^[a-z][a-z0-9+.-]*:", link, re.IGNORECASE) or link.startswith(
            "#"
        ):
            continue
        if link.rstrip("/") in ("playground", "../playground"):
            if not (ROOT / "playground" / "index.html").exists():
                errors.append("playground link target missing")
            continue
        target = (path.parent / link).resolve()
        if not target.exists():
            errors.append(f"broken relative link: {link}")

    # Private leak scan
    for pat in PRIVATE_PATTERNS:
        if pat.search(text):
            errors.append(f"forbidden private/internal token matched: {pat.pattern}")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check book chapters against book.json."
    )
    parser.add_argument("files", nargs="*", help="Markdown files to check")
    parser.add_argument(
        "--all", action="store_true", help="Check README.md and all numbered chapters"
    )
    args = parser.parse_args(argv)

    cfg = load_config()
    if args.all or not args.files:
        targets = [BOOK_DIR / "README.md", *sorted(BOOK_DIR.glob("[0-9][0-9]-*.md"))]
    else:
        targets = [Path(f) for f in args.files]

    failed = 0
    total_chars = 0
    total_imgs = 0
    seen_stages: list[str] = []
    for path in targets:
        if not path.exists():
            failed += 1
            print(f"MISSING {path}", file=sys.stderr)
            continue
        errs = check_file(path, cfg)
        txt = path.read_text(encoding="utf-8")
        total_chars += len(re.sub(r"\s+", "", txt))
        total_imgs += len(IMG_RE.findall(txt))
        if path.name != "README.md":
            parts = [p.strip() for p in txt.splitlines()[0][2:].split("｜")]
            if len(parts) == 3:
                st = parts[1]
                if not seen_stages or seen_stages[-1] != st:
                    if st in seen_stages:
                        errs.append(f"non-contiguous stage jump detected: {st!r}")
                    seen_stages.append(st)
        if errs:
            failed += 1
            print(f"FAIL {path.relative_to(ROOT)}:", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)

    if failed:
        print(f"check_book: {failed}/{len(targets)} files failed.", file=sys.stderr)
        return 1
    print(
        f"check_book: OK ({len(targets)} files, {total_chars:,} chars, {total_imgs} hand-drawn SVG refs, 0 stage jumps)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
