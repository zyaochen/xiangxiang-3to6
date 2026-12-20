#!/usr/bin/env python3
"""Unified deterministic hand-drawn SVG builder and CI checker.

Dispatches JSON figure specs under figures/<chapter>/<nn>.json to:
  - story_sketch.py : story_scene, activity_cards
  - sketch_svg.py   : evolution_chain, spacetime, log_tape, quorum_ring,
                      matrix_diff, decision_tree, state_machine

Usage:
  python3 tools/build_figures.py                # render all specs -> book/assets/<chapter>-<nn>.svg
  python3 tools/build_figures.py 03             # render only chapter 03*
  python3 tools/build_figures.py --check        # verify committed SVGs match specs + pass lint
  python3 tools/build_figures.py --preview 01   # render 2x PNG previews via local headless Chrome
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import sketch_svg
import story_sketch

FIGURES_DIR = ROOT / "figures"
ASSETS_DIR = ROOT / "book" / "assets"
PREVIEW_DIR = FIGURES_DIR / ".preview"

STORY_TYPES = {"story_scene", "activity_cards"}


def find_specs(prefixes: list[str]) -> list[Path]:
    specs = sorted(FIGURES_DIR.glob("*/*.json"))
    if not prefixes:
        return specs
    out = []
    for p in specs:
        folder = p.parent.name
        if any(folder.startswith(pref) or p.stem.startswith(pref) for pref in prefixes):
            out.append(p)
    return out


def svg_path_for(spec_path: Path) -> Path:
    return ASSETS_DIR / f"{spec_path.parent.name}-{spec_path.stem}.svg"


def render_one(spec_path: Path) -> tuple[str, list[str]]:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    seed = f"{spec_path.parent.name}/{spec_path.stem}"
    if spec.get("seed_salt"):
        seed += f"::{spec['seed_salt']}"
    kind = spec.get("type")
    if kind in STORY_TYPES:
        svg = story_sketch.render_storybook_svg(spec, seed)
        errors = story_sketch.lint_svg(svg)
        return svg, errors
    svg, errors = sketch_svg.render_spec(spec, seed)
    return svg, list(errors)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check hand-drawn SVGs.")
    parser.add_argument(
        "prefixes", nargs="*", help="Optional chapter prefixes (e.g. 00 01)"
    )
    parser.add_argument(
        "--check", action="store_true", help="Verify SVGs match specs & pass lint"
    )
    parser.add_argument(
        "--preview", action="store_true", help="Render 2x PNG previews via Chrome"
    )
    args = parser.parse_args(argv)

    specs = find_specs(args.prefixes)
    if not specs:
        print("No figure specs found.", file=sys.stderr)
        return 1

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0
    for spec_path in specs:
        rel = spec_path.relative_to(ROOT)
        svg_path = svg_path_for(spec_path)
        svg, errors = render_one(spec_path)
        if errors:
            failed += 1
            print(f"FAIL {rel}:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            continue

        if args.check:
            if not svg_path.exists():
                failed += 1
                print(
                    f"MISSING {svg_path.relative_to(ROOT)} (from {rel})",
                    file=sys.stderr,
                )
            elif svg_path.read_text(encoding="utf-8") != svg:
                failed += 1
                print(
                    f"DRIFT {svg_path.relative_to(ROOT)} does not match {rel}",
                    file=sys.stderr,
                )
        else:
            svg_path.write_text(svg, encoding="utf-8")
            if args.preview:
                PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
                png_path = PREVIEW_DIR / f"{svg_path.stem}.png"
                sketch_svg.render_png_preview(svg_path, png_path)

    if failed:
        print(f"build_figures: {failed}/{len(specs)} failed.", file=sys.stderr)
        return 1
    mode = "verified" if args.check else "built"
    print(f"build_figures: {mode} {len(specs)} hand-drawn SVGs cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
