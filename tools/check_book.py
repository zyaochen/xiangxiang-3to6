#!/usr/bin/env python3
"""Book quality gate for 想想的 3–6 岁成长手账 (book/ + book.json).

Checks:
  - Heading format: # STAR-NN｜<stage>｜<title> (stages declared in book.json)
  - Character count within configured bounds
  - At least min_figs hand-drawn SVG images per chapter, all existing under book/assets/
  - Required cozy parent + bedtime story sections present in chapters 01..21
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

        # Required sections for core chapters 01..21
        ch_num = int(path.name[:2])
        if 1 <= ch_num <= 21:
            for marker in ("睡前故事", "亲子游戏", "英语", "爸爸妈妈"):
                if marker not in text:
                    errors.append(f"missing expected section keyword {marker!r}")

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
    for path in targets:
        if not path.exists():
            failed += 1
            print(f"MISSING {path}", file=sys.stderr)
            continue
        errs = check_file(path, cfg)
        txt = path.read_text(encoding="utf-8")
        total_chars += len(re.sub(r"\s+", "", txt))
        total_imgs += len(IMG_RE.findall(txt))
        if errs:
            failed += 1
            print(f"FAIL {path.relative_to(ROOT)}:", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)

    if failed:
        print(f"check_book: {failed}/{len(targets)} files failed.", file=sys.stderr)
        return 1
    print(
        f"check_book: OK ({len(targets)} files, {total_chars:,} chars, {total_imgs} hand-drawn SVG refs)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
