#!/usr/bin/env python3
"""Storybook hand-drawn pure-SVG illustration engine for 想想的 3–6 岁成长手账.

Zero third-party dependencies — stdlib only, deterministic SHA-256 wobble, warm cream dot-grid
paper (#FCFBF7), light/dark-mode safe, zero <foreignObject>/<script>, and built-in geometric
text-overlap & clipping validation.

Supports two storybook figure types:
  - story_scene    : Warm hand-drawn fairytale + Chinese mythology bedtime story illustration
  - activity_cards : 3-card hand-drawn weekend family activity & parent-relay deck
"""

from __future__ import annotations

import hashlib
import math
import random
import unicodedata
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

PAPER_BG = "#FCFBF7"
PAPER_BORDER = "#DFD8C8"
PAPER_DOT = "#E7E1D3"
INK = "#2B2D42"
MUTED = "#5C6378"

FONT_HAND = (
    "'HanziPen SC', 'Kaiti SC', 'STKaiti', 'LXGW WenKai', "
    "'Comic Sans MS', 'PingFang SC', 'Hiragino Sans GB', "
    "'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
)
FONT_UI = (
    "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', "
    "'Noto Sans CJK SC', -apple-system, BlinkMacSystemFont, sans-serif"
)

TONES: dict[str, dict[str, str]] = {
    "coral": {
        "stroke": "#C85A32",
        "fill": "#FCEAE3",
        "text": "#7C2D12",
        "accent": "#E07A5F",
    },
    "blue": {
        "stroke": "#2563EB",
        "fill": "#DBEAFE",
        "text": "#1E3A8A",
        "accent": "#60A5FA",
    },
    "amber": {
        "stroke": "#B45309",
        "fill": "#FEF3C7",
        "text": "#78350F",
        "accent": "#F59E0B",
    },
    "green": {
        "stroke": "#15803D",
        "fill": "#DCFCE7",
        "text": "#14532D",
        "accent": "#34D399",
    },
    "purple": {
        "stroke": "#6D28D9",
        "fill": "#EDE9FE",
        "text": "#4C1D95",
        "accent": "#A78BFA",
    },
    "teal": {
        "stroke": "#0F766E",
        "fill": "#CCFBF1",
        "text": "#134E4A",
        "accent": "#2DD4BF",
    },
    "rose": {
        "stroke": "#BE185D",
        "fill": "#FCE7F3",
        "text": "#831843",
        "accent": "#F472B6",
    },
    "slate": {
        "stroke": "#475569",
        "fill": "#F1F5F9",
        "text": "#334155",
        "accent": "#94A3B8",
    },
}

NO_LINE_START = set("，。、；：！？）》】」』.,;:!?)]}")


def _f1(v: float) -> str:
    s = f"{v:.1f}"
    return "0.0" if s == "-0.0" else s


def _rng(seed: str, elem_id: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}::{elem_id}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _tone(name: str | None, default: str = "amber") -> dict[str, str]:
    return TONES.get(name or default, TONES[default])


def _char_w(ch: str) -> float:
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    if ch in " ilI1.,;:'|!":
        return 0.34
    if ch in "mwMW@#%":
        return 0.78
    return 0.56


def _text_w(text: str, font_size: float) -> float:
    return sum(_char_w(ch) for ch in text) * font_size


def _tokenize(para: str) -> list[str]:
    """Keep ASCII words together while splitting CJK characters individually for clean wrapping."""
    tokens: list[str] = []
    buf = ""
    for ch in para:
        if ch.isascii() and (ch.isalnum() or ch in "'’-"):
            buf += ch
        else:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    return tokens


def _wrap(text: str, max_w: float, font_size: float, max_lines: int = 4) -> list[str]:
    if not text:
        return []
    lines: list[str] = []
    for para in text.split("\n"):
        cur = ""
        cur_w = 0.0
        for tok in _tokenize(para):
            tw = _text_w(tok, font_size)
            if cur and cur_w + tw > max_w and tok not in NO_LINE_START:
                lines.append(cur.rstrip())
                cur = tok.lstrip()
                cur_w = _text_w(cur, font_size)
            else:
                cur += tok
                cur_w += tw
        if cur:
            lines.append(cur.rstrip())
    if len(lines) > max_lines:
        trimmed = lines[:max_lines]
        last = trimmed[-1]
        while last and _text_w(last + "…", font_size) > max_w:
            last = last[:-1]
        trimmed[-1] = last + "…"
        return trimmed
    return lines


def _lin_grad(id_: str, a: str, b: str, c: str | None = None) -> str:
    mid = f'<stop offset="55%" stop-color="{c}"/>' if c else ""
    if c:
        return (
            f'<linearGradient id="{id_}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0%" stop-color="{a}"/>{mid}'
            f'<stop offset="100%" stop-color="{b}"/></linearGradient>'
        )
    return (
        f'<linearGradient id="{id_}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{a}"/>'
        f'<stop offset="100%" stop-color="{b}"/></linearGradient>'
    )


def _rad_grad(
    id_: str,
    stops: list[tuple[float, str, float | None]],
    cx: float = 0.42,
    cy: float = 0.36,
    r: float = 0.78,
) -> str:
    body = "".join(
        f'<stop offset="{int(off * 100)}%" stop-color="{col}"'
        + ("" if op is None else f' stop-opacity="{op}"')
        + "/>"
        for off, col, op in stops
    )
    return f'<radialGradient id="{id_}" cx="{cx}" cy="{cy}" r="{r}">{body}</radialGradient>'


def _build_finer_defs() -> list[str]:
    """Shared finer-art gradients: one id per gradient, referenced by every layer on the page."""
    d: list[str] = []
    # Skies & ground washes
    d.append(_lin_grad("fx-skyDay", "#CFEAFF", "#FFF8E2", "#EAF7FF"))
    d.append(_lin_grad("fx-skySnow", "#CBE1FA", "#FFFFFF", "#EDF5FF"))
    d.append(_lin_grad("fx-skyDawn", "#FFE6C2", "#FFF9EC", "#FFF2D8"))
    d.append(_lin_grad("fx-skyDusk", "#F6C9A2", "#FFF0DA", "#FBDDB8"))
    d.append(_lin_grad("fx-skySunset", "#F8BE84", "#FFEFD0", "#FDD9AE"))
    d.append(_lin_grad("fx-skyTwilight", "#27335C", "#A08FB8", "#5E6096"))
    d.append(_lin_grad("fx-skyFestival", "#3B3676", "#C08AA0", "#6B5B9E"))
    d.append(_lin_grad("fx-skyLavender", "#C6CBF7", "#FBE8F1", "#E2E4FB"))
    d.append(_lin_grad("fx-skyWarm", "#FFF1DA", "#FCE9CE", "#FFF6E6"))
    d.append(_lin_grad("fx-skyMint", "#E6F6E4", "#C6EBD0", "#D6F1DA"))
    d.append(_lin_grad("fx-skyAzure", "#CFEAFB", "#F4FBFE", "#E0F3FD"))
    d.append(_lin_grad("fx-skyOcean", "#8FD2F2", "#E8F8FF", "#BEE7FA"))
    d.append(_lin_grad("fx-skyRose", "#FBDCEB", "#FFF6EE", "#FDEBF3"))
    d.append(_lin_grad("fx-hill1", "#D8ECBC", "#BCDD9C"))
    d.append(_lin_grad("fx-hill2", "#C4E0A2", "#A3CB84"))
    d.append(_lin_grad("fx-hillBlue", "#D6E6FA", "#B4CCEE"))
    d.append(_lin_grad("fx-snowHill", "#FFFFFF", "#E2EDF9"))
    d.append(_lin_grad("fx-peak", "#D2E4F8", "#F2F8FF"))
    d.append(_lin_grad("fx-water", "#C6E8EC", "#93C9D6"))
    d.append(_lin_grad("fx-sand", "#FBEBC4", "#EFD394"))
    d.append(_lin_grad("fx-wood", "#F1D3A8", "#D3A673"))
    d.append(_lin_grad("fx-bark", "#C08F63", "#8F6646"))
    d.append(_lin_grad("fx-bamboo", "#B4DE94", "#64A860"))
    d.append(_lin_grad("fx-cardWarm", "#FFF8E6", "#FCECC6"))
    d.append(_lin_grad("fx-cardBlue", "#EAF3FF", "#D6E6FF"))
    d.append(_lin_grad("fx-cardPink", "#FDEFF6", "#F9DAEA"))
    d.append(_lin_grad("fx-tape", "#FFF7DA", "#F4E0A2"))
    # Hair & fabrics
    d.append(_lin_grad("fx-hairgirl", "#7A5442", "#4A3027"))
    d.append(_lin_grad("fx-hairmum", "#8A6350", "#5A3C30"))
    d.append(_lin_grad("fx-hairBlack", "#554448", "#2A2024"))
    d.append(_lin_grad("fx-hairGold", "#FBD970", "#DDA53A", "#F0C356"))
    d.append(_lin_grad("fx-hairOrange", "#F59A5A", "#CE6326"))
    d.append(_lin_grad("fx-hairSilver", "#EEF3FA", "#B9C6D8"))
    d.append(_lin_grad("fx-hairBlue", "#6A8FD8", "#3B5FA8"))
    d.append(_lin_grad("fx-pyjama", "#FBC4BB", "#F0918A"))
    d.append(_lin_grad("fx-mumtop", "#B9D8CB", "#8FB4A5"))
    d.append(_lin_grad("fx-armor", "#FFF0CF", "#E8C486"))
    d.append(_lin_grad("fx-mint", "#E4F6EE", "#BFE3D2"))
    d.append(_lin_grad("fx-goldCloth", "#FFEAA6", "#F3C75E"))
    d.append(_lin_grad("fx-lavenderCloth", "#EFE8FF", "#C9B8F0"))
    d.append(_lin_grad("fx-iceCloth", "#F4FBFF", "#C9E6F8"))
    d.append(_lin_grad("fx-roseCloth", "#FFE8F0", "#F5BFD1"))
    d.append(_lin_grad("fx-tealCloth", "#E4F8F4", "#A9DDD3"))
    d.append(_lin_grad("fx-dragonCloth", "#F6FBE8", "#CFE8B5"))
    d.append(_lin_grad("fx-armyCloth", "#FFF4E2", "#EFCFA2"))
    d.append(_lin_grad("fx-cloakRed", "#F59A8E", "#C85F58"))
    d.append(_lin_grad("fx-cloakBlue", "#B5C8F0", "#7C99D4"))
    d.append(_lin_grad("fx-tailTeal", "#B8F0E4", "#58B9AE"))
    d.append(_lin_grad("fx-tailOrange", "#FFD7A6", "#EE9A4E"))
    # Ported finalized looks from the little-books repo (same ids, stops and names).
    d.append(
        _rad_grad(
            "xg-iris", [(0, "#7A5230", None), (1, "#2E1C12", None)], 0.5, 0.8, 0.8
        )
    )
    d.append(
        _rad_grad("xg-blush", [(0, "#F0857C", 0.6), (1, "#F0857C", 0)], 0.5, 0.5, 0.5)
    )
    d.append(
        _rad_grad(
            "xg-face",
            [(0, "#FFF0E2", None), (0.65, "#FFE0CA", None), (1, "#F6C6A8", None)],
            0.42,
            0.38,
            0.72,
        )
    )
    d.append(_lin_grad("xg-hairgirl", "#7A5442", "#4A3027"))
    d.append(_lin_grad("xg-pyjama", "#FBC4BB", "#F0918A"))
    d.append(_lin_grad("xg-hairmum", "#8A6350", "#5A3C30"))
    d.append(_lin_grad("xg-mumtop", "#B9D8CB", "#8FB4A5"))
    d.append(
        _rad_grad(
            "xg-bunnyfur",
            [(0, "#FFFDF9", None), (0.6, "#F7EBDC", None), (1, "#E8D2BC", None)],
            0.4,
            0.3,
            0.8,
        )
    )
    d.append(
        _rad_grad(
            "xg-cream", [(0, "#FFFBF2", None), (1, "#F6DDBB", None)], 0.4, 0.3, 0.8
        )
    )
    d.append(
        _rad_grad(
            "xg-bearfur",
            [(0, "#F7D5A0", None), (0.55, "#DFAE72", None), (1, "#BE8A54", None)],
            0.4,
            0.3,
            0.8,
        )
    )
    d.append(
        _rad_grad(
            "xg-bearbelly", [(0, "#FFF6E6", None), (1, "#EFD5AC", None)], 0.4, 0.3, 0.8
        )
    )
    d.append(
        _rad_grad(
            "xg-fur",
            [(0, "#FFD39A", None), (0.55, "#F2AE63", None), (1, "#D98B42", None)],
            0.4,
            0.3,
            0.8,
        )
    )
    d.append(
        _rad_grad("xg-glow", [(0, "#FFE7A8", 0.75), (1, "#FFE7A8", 0)], 0.5, 0.5, 0.5)
    )
    # Radial forms
    d.append(
        _rad_grad(
            "fx-skin",
            [(0, "#FFF3E6", None), (0.62, "#FFE3CD", None), (1, "#F5C4A4", None)],
        )
    )
    d.append(
        _rad_grad(
            "fx-skinWarm",
            [(0, "#FFE8CF", None), (0.62, "#F2C39B", None), (1, "#D99C6E", None)],
            0.42,
            0.38,
            0.78,
        )
    )
    d.append(
        _rad_grad(
            "fx-mane",
            [(0, "#F8BE6B", None), (0.6, "#DF8B3B", None), (1, "#B86624", None)],
            0.4,
            0.32,
            0.82,
        )
    )
    d.append(
        _rad_grad("fx-blush", [(0, "#F0857C", 0.62), (1, "#F0857C", 0)], 0.5, 0.5, 0.5)
    )
    d.append(
        _rad_grad("fx-iris", [(0, "#7A5230", None), (1, "#2E1C12", None)], 0.5, 0.8)
    )
    d.append(
        _rad_grad("fx-glow", [(0, "#FFE7A8", 0.75), (1, "#FFE7A8", 0)], 0.5, 0.5, 0.5)
    )
    d.append(
        _rad_grad("fx-shadow", [(0, "#8A6A4A", 0.30), (1, "#8A6A4A", 0)], 0.5, 0.5, 0.5)
    )
    d.append(
        _rad_grad(
            "fx-sun",
            [(0, "#FFF7D2", None), (0.6, "#FFE7A0", None), (1, "#FFD977", None)],
        )
    )
    d.append(
        _rad_grad(
            "fx-moon",
            [(0, "#FFF9DC", None), (0.55, "#FFEDA8", None), (1, "#F6CE77", None)],
        )
    )
    d.append(
        _rad_grad(
            "fx-white",
            [(0, "#FFFFFF", None), (0.62, "#FBF7F0", None), (1, "#E8DAC8", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-cloud",
            [(0, "#FFFFFF", None), (0.68, "#F2F7FC", None), (1, "#DCE8F5", None)],
            0.4,
            0.28,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-bunny",
            [(0, "#FFFDF9", None), (0.6, "#F7EBDC", None), (1, "#E4CDB6", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-bearfur",
            [(0, "#F9D9A6", None), (0.55, "#E2B175", None), (1, "#BE8A54", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(_rad_grad("fx-bearbelly", [(0, "#FFF6E6", None), (1, "#EFD5AC", None)]))
    d.append(
        _rad_grad(
            "fx-fur",
            [(0, "#FFD39A", None), (0.55, "#F2AE63", None), (1, "#D98B42", None)],
            0.4,
            0.3,
            0.8,
        )
    )
    d.append(_rad_grad("fx-cream", [(0, "#FFFBF2", None), (1, "#F6DDBB", None)]))
    d.append(
        _rad_grad(
            "fx-foxfur",
            [(0, "#FFDDB0", None), (0.55, "#F9A95B", None), (1, "#DC8336", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-redpanda",
            [(0, "#FFD6AE", None), (0.55, "#F29450", None), (1, "#CE7234", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-lion",
            [(0, "#FFF0C2", None), (0.55, "#F9C862", None), (1, "#DE9A34", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-elephant",
            [(0, "#F0F5FA", None), (0.6, "#C9D8E7", None), (1, "#A3B8CB", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-mouse",
            [(0, "#FBFCFE", None), (0.6, "#DEE5EE", None), (1, "#B9C5D3", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-deer",
            [(0, "#FFF6E2", None), (0.55, "#F5DCAC", None), (1, "#DFBD80", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-dragon",
            [(0, "#D6F3BE", None), (0.55, "#90D480", None), (1, "#62A956", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-bird",
            [(0, "#E3F0FF", None), (0.55, "#AECDF6", None), (1, "#7EA9E1", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-owl",
            [(0, "#DEBD97", None), (0.6, "#B78F68", None), (1, "#8C684A", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(_rad_grad("fx-owlbelly", [(0, "#FFF8E8", None), (1, "#EAD4B4", None)]))
    d.append(
        _rad_grad(
            "fx-frogskin",
            [(0, "#D5EDB4", None), (0.6, "#9FCB80", None), (1, "#78AA60", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(_rad_grad("fx-frogbelly", [(0, "#F8FCEE", None), (1, "#DCEBC2", None)]))
    d.append(
        _rad_grad(
            "fx-duck",
            [(0, "#FFF6BE", None), (0.6, "#FFE07A", None), (1, "#EFBE55", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(_rad_grad("fx-duckbelly", [(0, "#FFFBE4", None), (1, "#F7E19A", None)]))
    d.append(
        _rad_grad(
            "fx-gold",
            [(0, "#FFF4C0", None), (0.55, "#FBD35C", None), (1, "#E7AC32", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-rose",
            [(0, "#FFE6EE", None), (0.55, "#F8AEC6", None), (1, "#E07E9E", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-blue",
            [(0, "#E7F2FF", None), (0.55, "#AFD0F7", None), (1, "#7AA6E0", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-green",
            [(0, "#E8F7DE", None), (0.55, "#AFDB95", None), (1, "#7FBA6A", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-leaf",
            [(0, "#B5D88F", None), (0.6, "#8FBB78", None), (1, "#6F9E60", None)],
            0.38,
            0.28,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-purple",
            [(0, "#F2ECFF", None), (0.55, "#C7B7F2", None), (1, "#9C86DC", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-teal",
            [(0, "#E2F7F3", None), (0.55, "#9AD9D1", None), (1, "#68B6AE", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-orange",
            [(0, "#FFEBD4", None), (0.55, "#FABD76", None), (1, "#E59444", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-red",
            [(0, "#FFE5DE", None), (0.55, "#F6A192", None), (1, "#DC7666", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-ice",
            [(0, "#F6FCFF", None), (0.55, "#C9E7FA", None), (1, "#96C8EC", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    d.append(
        _rad_grad(
            "fx-dark",
            [(0, "#6E7794", None), (0.6, "#454E6C", None), (1, "#2E3550", None)],
            0.4,
            0.3,
            0.85,
        )
    )
    return d


FINER_DEFS = _build_finer_defs()

# Tone card gradients for activity cards (fill -> a touch deeper, light from top-left).
TONE_GRADS = (
    (
        '<linearGradient id="fx-toneCoral" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#FFF3EE"/><stop offset="100%" stop-color="#FADCD0"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneBlue" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#EEF5FF"/><stop offset="100%" stop-color="#D2E2FB"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneAmber" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#FFF7E0"/><stop offset="100%" stop-color="#FCE6B0"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneGreen" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#EEFCEF"/><stop offset="100%" stop-color="#CFF3D8"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-tonePurple" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#F5F1FF"/><stop offset="100%" stop-color="#DED6FA"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneTeal" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#EDFBF8"/><stop offset="100%" stop-color="#C4F0E8"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneRose" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#FEF0F6"/><stop offset="100%" stop-color="#F9D2E4"/></linearGradient>'
    ),
    (
        '<linearGradient id="fx-toneSlate" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#F6F8FB"/><stop offset="100%" stop-color="#DCE3EC"/></linearGradient>'
    ),
)
FINER_DEFS = FINER_DEFS + list(TONE_GRADS)


def _svg_header(
    width: int, height: int, seed: str, title: str, subtitle: str, badge: str
) -> list[str]:
    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img" aria-label="{escape(title)}">'
        ),
        "<defs>",
        '<pattern id="dotGrid" width="22" height="22" patternUnits="userSpaceOnUse">',
        f'<circle cx="4" cy="4" r="1.15" fill="{PAPER_DOT}"/>',
        "</pattern>",
        (
            '<radialGradient id="washPeach" cx="50%" cy="50%" r="50%">'
            '<stop offset="0%" stop-color="#FDE68A" stop-opacity="0.32"/>'
            '<stop offset="100%" stop-color="#FDE68A" stop-opacity="0"/></radialGradient>'
        ),
        (
            '<radialGradient id="washMint" cx="50%" cy="50%" r="50%">'
            '<stop offset="0%" stop-color="#A7F3D0" stop-opacity="0.30"/>'
            '<stop offset="100%" stop-color="#A7F3D0" stop-opacity="0"/></radialGradient>'
        ),
        (
            '<radialGradient id="washSky" cx="50%" cy="50%" r="50%">'
            '<stop offset="0%" stop-color="#BAE6FD" stop-opacity="0.28"/>'
            '<stop offset="100%" stop-color="#BAE6FD" stop-opacity="0"/></radialGradient>'
        ),
        *FINER_DEFS,
        "</defs>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="{PAPER_BG}"/>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="url(#dotGrid)"/>',
        '<circle cx="110" cy="84" r="120" fill="url(#washPeach)"/>',
        f'<circle cx="{width - 110}" cy="92" r="130" fill="url(#washMint)"/>',
        f'<circle cx="{width // 2}" cy="{height - 46}" r="150" fill="url(#washSky)"/>',
        (
            f'<rect x="12" y="12" width="{width - 24}" height="{height - 24}" rx="18" '
            f'fill="none" stroke="{PAPER_BORDER}" stroke-width="1.6" stroke-dasharray="7,5"/>'
        ),
    ]
    # Highlighter title stroke
    tw = min(width - 230, max(240, _text_w(title, 24) + 26))
    out.append(
        f'<rect x="34" y="34" width="{_f1(tw)}" height="16" rx="7" fill="#FDE68A" opacity="0.65"/>'
    )
    out.append(
        f'<text x="40" y="48" font-family="{FONT_HAND}" font-size="24" font-weight="700" '
        f'fill="{INK}">{escape(title)}</text>'
    )
    if subtitle:
        out.append(
            f'<text x="40" y="72" font-family="{FONT_UI}" font-size="13.5" fill="{MUTED}">'
            f"{escape(subtitle)}</text>"
        )
    if badge:
        bw = max(92, _text_w(badge, 12.5) + 28)
        bx = width - bw - 34
        rng = _rng(seed, "badge")
        out.extend(
            _sketch_rect(
                bx,
                26,
                bw,
                32,
                fill="url(#fx-cardCoral)",
                stroke="#C85A32",
                rng=rng,
                rx=14,
                sw=1.5,
                shadow=False,
            )
        )
        out.append(
            f'<text x="{_f1(bx + bw / 2)}" y="47" text-anchor="middle" '
            f'font-family="{FONT_HAND}" font-size="12.5" font-weight="700" fill="#7C2D12">'
            f"{escape(badge)}</text>"
        )
    return out


def _sketch_rect(
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str,
    stroke: str,
    rng: random.Random,
    rx: float = 12.0,
    sw: float = 1.8,
    shadow: bool = True,
    dashed: bool = False,
) -> list[str]:
    """Soft paper card: tinted drop shadow, gradient/plain fill, thin same-hue stroke."""
    del rng  # kept for signature compatibility; the finer card has no wobble
    out: list[str] = []
    if shadow:
        out.append(
            f'<rect x="{_f1(x + 3.0)}" y="{_f1(y + 4.0)}" width="{_f1(w)}" height="{_f1(h)}" '
            f'rx="{_f1(rx)}" fill="#D9CBB2" opacity="0.5"/>'
        )
    dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
    out.append(
        f'<rect x="{_f1(x)}" y="{_f1(y)}" width="{_f1(w)}" height="{_f1(h)}" '
        f'rx="{_f1(rx)}" fill="{fill}" stroke="{stroke}" stroke-width="{_f1(sw)}"{dash_attr}/>'
    )
    return out


def _tape(cx: float, cy: float, angle: float, color: str = "url(#fx-tape)") -> str:
    return (
        f'<g transform="translate({_f1(cx)},{_f1(cy)}) rotate({_f1(angle)})">'
        f'<rect x="-34" y="-9" width="68" height="18" rx="3" fill="{color}" '
        f'stroke="#D4B475" stroke-width="0.9" opacity="0.88"/>'
        f'<path d="M-28,-5 H28" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity="0.45"/>'
        f"</g>"
    )


def _star_points(cx: float, cy: float, r_out: float, r_in: float) -> str:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append(f"{_f1(cx + r * math.cos(ang))},{_f1(cy + r * math.sin(ang))}")
    return " ".join(pts)


def _sparkle(
    cx: float, cy: float, r: float, fill: str = "url(#fx-gold)", stroke: str = "#D9A22B"
) -> str:
    """Four-point twinkle star with a soft gold gradient."""
    q = r * 0.30
    pts = [
        (cx, cy - r),
        (cx + q, cy - q),
        (cx + r, cy),
        (cx + q, cy + q),
        (cx, cy + r),
        (cx - q, cy + q),
        (cx - r, cy),
        (cx - q, cy - q),
    ]
    p = " ".join(f"{_f1(px)},{_f1(py)}" for px, py in pts)
    return f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="0.9" stroke-linejoin="round"/>'


def _cloud(cx: float, cy: float, s: float = 1.0, op: float = 0.96) -> str:
    """Soft layered cloud with a top-left sheen and a thin cool outline."""
    return (
        f'<g transform="translate({_f1(cx)},{_f1(cy)}) scale({_f1(s)})" opacity="{op}">'
        '<path d="M-46,16 Q-56,4 -40,1 Q-38,-16 -18,-15 Q-10,-30 10,-26 Q30,-28 34,-11 '
        'Q50,-11 47,5 Q46,16 32,16 Z" fill="url(#fx-cloud)" stroke="#C9DDF0" stroke-width="1.3" stroke-linejoin="round"/>'
        '<path d="M-30,-4 Q-18,-14 -2,-11" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" opacity="0.9"/>'
        '<path d="M-36,10 Q0,14 36,10" fill="none" stroke="#DCE9F6" stroke-width="1.6" stroke-linecap="round" opacity="0.7"/>'
        "</g>"
    )


def _tree(cx: float, base_y: float, s: float = 1.0, fruit: str = "#F472B6") -> str:
    """Storybook tree: gradient bark trunk, two layered canopy lobes, fruit dots and sheen."""
    return (
        f'<g transform="translate({_f1(cx)},{_f1(base_y)}) scale({_f1(s)})">'
        '<ellipse cx="0" cy="2" rx="36" ry="9" fill="url(#fx-shadow)"/>'
        '<path d="M-12,0 Q-9,-26 -7,-50 L7,-50 Q9,-26 12,0 Z" fill="url(#fx-bark)" stroke="#7E5A3E" stroke-width="1.3"/>'
        '<path d="M-5,-30 Q-2,-36 1,-42" fill="none" stroke="#E3BE94" stroke-width="2.2" stroke-linecap="round" opacity="0.6"/>'
        '<circle cx="0" cy="-78" r="40" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.4"/>'
        '<circle cx="-30" cy="-60" r="27" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.3"/>'
        '<circle cx="31" cy="-62" r="29" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.3"/>'
        '<circle cx="-8" cy="-104" r="22" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.3"/>'
        '<path d="M-20,-100 Q-2,-118 18,-106" fill="none" stroke="#EAF7D8" stroke-width="3.2" stroke-linecap="round" opacity="0.55"/>'
        '<circle cx="-16" cy="-78" r="4.4" fill="url(#fx-gold)"/>'
        f'<circle cx="14" cy="-64" r="4" fill="{fruit}"/>'
        '<circle cx="24" cy="-88" r="3.6" fill="url(#fx-gold)"/>'
        "</g>"
    )


def _bush(cx: float, base_y: float, s: float = 1.0) -> str:
    return (
        f'<g transform="translate({_f1(cx)},{_f1(base_y)}) scale({_f1(s)})">'
        '<ellipse cx="0" cy="2" rx="30" ry="7" fill="url(#fx-shadow)"/>'
        '<circle cx="0" cy="-14" r="20" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.2"/>'
        '<circle cx="-17" cy="-8" r="14" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.2"/>'
        '<circle cx="18" cy="-8" r="15" fill="url(#fx-leaf)" stroke="#5E8C52" stroke-width="1.2"/>'
        '<path d="M-12,-22 Q-2,-30 9,-24" fill="none" stroke="#EAF7D8" stroke-width="2.4" stroke-linecap="round" opacity="0.55"/>'
        '<circle cx="6" cy="-10" r="2.8" fill="url(#fx-rose)"/>'
        "</g>"
    )


def _flower(
    cx: float, cy: float, s: float, petal: str, center: str = "url(#fx-gold)"
) -> str:
    out = [f'<g transform="translate({_f1(cx)},{_f1(cy)}) scale({_f1(s)})">']
    for i in range(5):
        ang = i * 72.0
        out.append(
            f'<ellipse cx="0" cy="-5.4" rx="3.4" ry="5.2" transform="rotate({_f1(ang)})" '
            f'fill="{petal}" stroke="#D98CA0" stroke-width="0.7" opacity="0.95"/>'
        )
    out.append(
        f'<circle cx="0" cy="0" r="2.8" fill="{center}" stroke="#C98A1E" stroke-width="0.6"/>'
    )
    out.append("</g>")
    return "".join(out)


def _lantern(
    cx: float,
    cy: float,
    s: float = 1.0,
    tone: str = "red",
    string_top: float | None = None,
) -> str:
    """Festive paper lantern: warm halo, ribbed gradient body, gold caps and tassel."""
    body = "url(#fx-red)" if tone == "red" else "url(#fx-gold)"
    edge = "#B94A40" if tone == "red" else "#C98F22"
    out = [f'<g transform="translate({_f1(cx)},{_f1(cy)}) scale({_f1(s)})">']
    out.append('<circle cx="0" cy="0" r="26" fill="url(#fx-glow)" opacity="0.85"/>')
    if string_top is not None:
        out.append(
            f'<line x1="0" y1="{_f1(string_top)}" x2="0" y2="-13" stroke="#A9855A" stroke-width="1.2"/>'
        )
    out.append(
        f'<rect x="-6" y="-15" width="12" height="4" rx="2" fill="url(#fx-gold)" stroke="{edge}" stroke-width="0.7"/>'
        f'<ellipse cx="0" cy="0" rx="14" ry="12" fill="{body}" stroke="{edge}" stroke-width="1.2"/>'
        f'<path d="M-7,-11 Q-10,0 -7,11 M0,-12 V12 M7,-11 Q10,0 7,11" fill="none" stroke="{edge}" stroke-width="0.9" opacity="0.45"/>'
        f'<ellipse cx="-5" cy="-5" rx="4" ry="3" fill="#FFFFFF" opacity="0.35"/>'
        f'<rect x="-5" y="11" width="10" height="3.5" rx="1.5" fill="url(#fx-gold)" stroke="{edge}" stroke-width="0.7"/>'
        f'<line x1="0" y1="14" x2="0" y2="25" stroke="#F5C13F" stroke-width="1.8" stroke-linecap="round"/>'
        f'<path d="M-3,20 L3,20 M-2.5,23 L2.5,23" stroke="#F5C13F" stroke-width="1.4" stroke-linecap="round"/>'
    )
    out.append("</g>")
    return "".join(out)


def _hill(
    x: float,
    ground: float,
    y_off: float,
    w: float,
    fill: str,
    stroke: str,
    sw: float = 1.3,
) -> str:
    """One rolling hill band closing down to the bottom of the scene."""
    return (
        f'<path d="M{_f1(x + 2)},{_f1(ground + y_off)} Q{_f1(x + w * 0.26)},{_f1(ground - 22 + y_off)} '
        f"{_f1(x + w * 0.52)},{_f1(ground + y_off - 2)} Q{_f1(x + w * 0.78)},{_f1(ground - 18 + y_off)} "
        f"{_f1(x + w - 2)},{_f1(ground + y_off - 6)} L{_f1(x + w - 2)},{_f1(ground + 80)} "
        f'L{_f1(x + 2)},{_f1(ground + 80)} Z" fill="{fill}" stroke="{stroke}" stroke-width="{_f1(sw)}"/>'
    )


# ---------------- Hand-drawn Storybook Backdrops ---------------- #


def _draw_backdrop(
    kind: str, x: float, y: float, w: float, h: float, rng: random.Random
) -> list[str]:
    """Finer-art backdrop: graded sky, soft mid-ground layers, top-left light, quiet foreground."""
    out: list[str] = []
    # Base clipped canvas frame inside the sketchbook page
    out.append(
        f'<rect x="{_f1(x)}" y="{_f1(y)}" width="{_f1(w)}" height="{_f1(h)}" rx="16" '
        f'fill="url(#fx-cardWarm)" stroke="{PAPER_BORDER}" stroke-width="1.6"/>'
    )
    ground_y = y + h - 78

    def sky(fill: str, bottom: float = 70.0) -> None:
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - bottom)}" '
            f'rx="14" fill="{fill}"/>'
        )

    if kind == "snow_castle":
        sky("url(#fx-skySnow)")
        # Distant snow peaks
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} L{_f1(x + w * 0.24)},{_f1(ground_y - 82)} '
            f"L{_f1(x + w * 0.46)},{_f1(ground_y - 24)} L{_f1(x + w * 0.72)},{_f1(ground_y - 92)} "
            f'L{_f1(x + w - 2)},{_f1(ground_y - 18)} L{_f1(x + w - 2)},{_f1(ground_y + 20)} L{_f1(x + 2)},{_f1(ground_y + 20)} Z" '
            'fill="url(#fx-peak)" stroke="#A9C4E2" stroke-width="1.2"/>'
        )
        # Soft aurora ribbons
        out.append(
            f'<path d="M{_f1(x + 24)},{_f1(y + 56)} Q{_f1(x + w * 0.3)},{_f1(y + 20)} '
            f'{_f1(x + w * 0.55)},{_f1(y + 58)} T{_f1(x + w - 24)},{_f1(y + 42)}" '
            'fill="none" stroke="#A9DCFF" stroke-width="13" stroke-linecap="round" opacity="0.45"/>'
            f'<path d="M{_f1(x + 40)},{_f1(y + 78)} Q{_f1(x + w * 0.34)},{_f1(y + 44)} '
            f'{_f1(x + w * 0.6)},{_f1(y + 78)} T{_f1(x + w - 40)},{_f1(y + 64)}" '
            'fill="none" stroke="#C9B6FF" stroke-width="9" stroke-linecap="round" opacity="0.35"/>'
        )
        # Snow hills
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 6)} Q{_f1(x + w * 0.28)},{_f1(ground_y - 26)} '
            f"{_f1(x + w * 0.56)},{_f1(ground_y)} T{_f1(x + w - 2)},{_f1(ground_y - 8)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="url(#fx-snowHill)" stroke="#B7CBE2" stroke-width="1.3"/>'
        )
        # Ice castle with gradient walls, roofs and warm windows
        cx = x + 104
        cy = ground_y - 106
        out.append(
            f'<g opacity="0.95">'
            f'<rect x="{_f1(cx)}" y="{_f1(cy + 40)}" width="92" height="76" rx="5" fill="url(#fx-ice)" stroke="#7AA9D4" stroke-width="1.4"/>'
            f'<rect x="{_f1(cx - 26)}" y="{_f1(cy + 54)}" width="30" height="62" rx="4" fill="url(#fx-ice)" stroke="#7AA9D4" stroke-width="1.3"/>'
            f'<rect x="{_f1(cx + 90)}" y="{_f1(cy + 54)}" width="30" height="62" rx="4" fill="url(#fx-ice)" stroke="#7AA9D4" stroke-width="1.3"/>'
            f'<polygon points="{_f1(cx + 12)},{_f1(cy + 40)} {_f1(cx + 46)},{_f1(cy - 4)} {_f1(cx + 80)},{_f1(cy + 40)}" fill="url(#fx-purple)" stroke="#7A6BB5" stroke-width="1.4"/>'
            f'<polygon points="{_f1(cx - 30)},{_f1(cy + 54)} {_f1(cx - 11)},{_f1(cy + 22)} {_f1(cx + 8)},{_f1(cy + 54)}" fill="url(#fx-purple)" stroke="#7A6BB5" stroke-width="1.3"/>'
            f'<polygon points="{_f1(cx + 86)},{_f1(cy + 54)} {_f1(cx + 105)},{_f1(cy + 22)} {_f1(cx + 124)},{_f1(cy + 54)}" fill="url(#fx-purple)" stroke="#7A6BB5" stroke-width="1.3"/>'
            f'<path d="M{_f1(cx + 14)},{_f1(cy + 46)} V{_f1(cy + 112)}" stroke="#FFFFFF" stroke-width="2.4" opacity="0.55" stroke-linecap="round"/>'
            f'<rect x="{_f1(cx + 34)}" y="{_f1(cy + 80)}" width="24" height="34" rx="12" fill="url(#fx-gold)" stroke="#C9973A" stroke-width="1.2"/>'
            f'<rect x="{_f1(cx - 20)}" y="{_f1(cy + 70)}" width="18" height="22" rx="6" fill="url(#fx-gold)" stroke="#C9973A" stroke-width="1"/>'
            f"</g>"
        )
        # Snow crystals
        for i in range(8):
            sx = x + 66 + i * (w - 132) / 7 + rng.uniform(-14, 14)
            sy = y + 30 + (i % 3) * 30 + rng.uniform(-5, 5)
            r = 4.6 + (i % 2) * 2.2
            out.append(
                f'<g transform="translate({_f1(sx)},{_f1(sy)})" stroke="#8FBFEA" stroke-width="1.2" stroke-linecap="round" opacity="0.9">'
                f'<line x1="-{r}" y1="0" x2="{r}" y2="0"/>'
                f'<line x1="0" y1="-{r}" x2="0" y2="{r}"/>'
                f'<line x1="-{_f1(r * 0.68)}" y1="-{_f1(r * 0.68)}" x2="{_f1(r * 0.68)}" y2="{_f1(r * 0.68)}"/>'
                f'<line x1="-{_f1(r * 0.68)}" y1="{_f1(r * 0.68)}" x2="{_f1(r * 0.68)}" y2="-{_f1(r * 0.68)}"/>'
                f"</g>"
            )

    elif kind == "lotus_pond":
        sky("url(#fx-skyWarm)", 90.0)
        # Warm low sun with halo
        out.append(
            f'<circle cx="{_f1(x + w - 110)}" cy="{_f1(y + 64)}" r="46" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w - 110)}" cy="{_f1(y + 64)}" r="26" fill="url(#fx-sun)" stroke="#E2A940" stroke-width="1.3"/>'
        )
        # Misty far hills
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 8)} Q{_f1(x + w * 0.22)},{_f1(ground_y - 48)} '
            f"{_f1(x + w * 0.48)},{_f1(ground_y - 14)} Q{_f1(x + w * 0.74)},{_f1(ground_y - 44)} "
            f'{_f1(x + w - 2)},{_f1(ground_y - 12)} L{_f1(x + w - 2)},{_f1(ground_y + 6)} L{_f1(x + 2)},{_f1(ground_y + 6)} Z" '
            'fill="url(#fx-hill1)" stroke="#A9C892" stroke-width="1.1" opacity="0.9"/>'
        )
        # Pond water with ripples
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 8)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 26)} '
            f'{_f1(x + w - 2)},{_f1(ground_y - 8)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-water)" stroke="#6BA8B6" stroke-width="1.3"/>'
        )
        for rx_, ry_ in [(0.24, 30), (0.62, 46), (0.84, 24)]:
            out.append(
                f'<path d="M{_f1(x + w * rx_ - ry_)},{_f1(ground_y + 30)} q{_f1(ry_)},-4 {_f1(ry_ * 2)},0" '
                f'fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity="0.55"/>'
            )
        # Lotus pads & pink blooms
        for px, py, sc in [
            (x + 116, ground_y + 28, 1.0),
            (x + 268, ground_y + 46, 0.82),
            (x + w - 150, ground_y + 32, 1.08),
        ]:
            out.append(
                f'<g transform="translate({_f1(px)},{_f1(py)}) scale({_f1(sc)})">'
                '<ellipse cx="0" cy="10" rx="32" ry="7" fill="#3E7C8A" opacity="0.22"/>'
                '<path d="M-34,2 A34,12 0 1,0 34,2 L6,4 Z" fill="url(#fx-green)" stroke="#5E9160" stroke-width="1.1"/>'
                '<path d="M-22,-2 Q-20,-12 -16,-16 M-8,-4 Q-6,-16 -2,-20 M10,-4 Q10,-14 14,-17" fill="none" stroke="#5E9160" stroke-width="1" opacity="0.5"/>'
                '<path d="M-16,0 Q-12,-16 0,-20 Q12,-16 16,0 Z" fill="url(#fx-rose)" stroke="#CC7C95" stroke-width="1.1"/>'
                '<path d="M-26,2 Q-16,-12 -6,0 M26,2 Q16,-12 6,0" fill="url(#fx-rose)" stroke="#CC7C95" stroke-width="1"/>'
                '<circle cx="0" cy="-6" r="3" fill="url(#fx-gold)"/>'
                "</g>"
            )

    elif kind == "cloud_mountain":
        sky("url(#fx-skyAzure)", 70.0)
        # Distant peaks
        out.append(
            f'<path d="M{_f1(x + 12)},{_f1(ground_y + 10)} L{_f1(x + 150)},{_f1(y + 86)} '
            f"L{_f1(x + 280)},{_f1(ground_y + 10)} L{_f1(x + 420)},{_f1(y + 100)} "
            f"L{_f1(x + 560)},{_f1(ground_y + 10)} L{_f1(x + 690)},{_f1(y + 92)} "
            f'L{_f1(x + w - 30)},{_f1(ground_y + 10)} Z" fill="url(#fx-peak)" stroke="#9FBEDF" stroke-width="1.2" opacity="0.9"/>'
        )
        # Soft rainbow arc
        for idx, col in enumerate(
            ["#F6A79A", "#FAD58A", "#A8DCB4", "#A6CDF4", "#C7BCF2"]
        ):
            rr = 230 - idx * 9
            out.append(
                f'<path d="M{_f1(x + w * 0.5 - rr)},{_f1(ground_y + 12)} '
                f'A{rr},{rr - 65} 0 0,1 {_f1(x + w * 0.5 + rr)},{_f1(ground_y + 12)}" '
                f'fill="none" stroke="{col}" stroke-width="5" opacity="0.42"/>'
            )
        # Fluffy cloud floor
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 8)} Q{_f1(x + 90)},{_f1(ground_y - 26)} '
            f"{_f1(x + 190)},{_f1(ground_y + 2)} Q{_f1(x + 310)},{_f1(ground_y - 24)} "
            f"{_f1(x + 450)},{_f1(ground_y + 4)} Q{_f1(x + 610)},{_f1(ground_y - 22)} "
            f"{_f1(x + 760)},{_f1(ground_y + 2)} Q{_f1(x + 880)},{_f1(ground_y - 18)} "
            f"{_f1(x + w - 2)},{_f1(ground_y + 6)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="url(#fx-cloud)" stroke="#B7D4F0" stroke-width="1.4"/>'
        )
        out.append(_cloud(x + w * 0.2, y + 150, 0.8, 0.9))
        out.append(_cloud(x + w * 0.83, y + 172, 0.7, 0.85))

    elif kind == "moon_palace":
        sky("url(#fx-skyTwilight)", 4.0)
        # Glowing crescent moon in open sky between bubbles
        mx, my = x + w * 0.5 - 10, y + 70
        out.append(
            f'<circle cx="{_f1(mx + 14)}" cy="{_f1(my - 4)}" r="58" fill="url(#fx-glow)"/>'
        )
        out.append(
            f'<path d="M{_f1(mx)},{_f1(my - 36)} A40,40 0 1,0 {_f1(mx + 44)},{_f1(my + 26)} '
            f'A31,31 0 1,1 {_f1(mx)},{_f1(my - 36)} Z" fill="url(#fx-moon)" stroke="#DDA947" stroke-width="1.3"/>'
        )
        for i in range(14):
            sx = x + 65 + i * (w - 130) / 13
            sy = y + 32 + (i * 37) % 110
            sr = 3.6 + (i % 3) * 1.8
            out.append(_sparkle(sx, sy, sr, "#FFF3C4", "#E7C870"))
        # Distant jade pavilion on the cloud bank
        px = x + w * 0.18
        out.append(
            f'<g opacity="0.92">'
            f'<rect x="{_f1(px - 40)}" y="{_f1(ground_y - 86)}" width="80" height="56" rx="4" fill="url(#fx-purple)" stroke="#8D7BC0" stroke-width="1.2"/>'
            f'<path d="M{_f1(px - 58)},{_f1(ground_y - 86)} Q{_f1(px)},{_f1(ground_y - 118)} {_f1(px + 58)},{_f1(ground_y - 86)} Q{_f1(px)},{_f1(ground_y - 92)} {_f1(px - 58)},{_f1(ground_y - 86)} Z" fill="url(#fx-gold)" stroke="#C99B3C" stroke-width="1.2"/>'
            f'<rect x="{_f1(px - 8)}" y="{_f1(ground_y - 66)}" width="16" height="36" rx="6" fill="url(#fx-glow)"/>'
            f"</g>"
        )
        # Starlight cloud meadow
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 4)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 26)} '
            f'{_f1(x + w - 2)},{_f1(ground_y - 4)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-purple)" stroke="#8E7CC0" stroke-width="1.3" opacity="0.92"/>'
        )
        out.append(_cloud(x + w * 0.84, y + 146, 0.72, 0.9))

    elif kind == "ocean_palace":
        sky("url(#fx-skyOcean)", 4.0)
        # Light shafts from top-left
        for rx_pos in [x + 120, x + 420, x + 730]:
            out.append(
                f'<polygon points="{_f1(rx_pos)},{_f1(y + 4)} {_f1(rx_pos + 64)},{_f1(y + 4)} '
                f'{_f1(rx_pos + 128)},{_f1(ground_y)} {_f1(rx_pos - 12)},{_f1(ground_y)}" '
                f'fill="#FFFFFF" opacity="0.22"/>'
            )
        # Distant coral palace
        cx0 = x + w * 0.72
        out.append(
            f'<g opacity="0.9">'
            f'<rect x="{_f1(cx0 - 52)}" y="{_f1(ground_y - 76)}" width="104" height="70" rx="10" fill="url(#fx-teal)" stroke="#5A9FA0" stroke-width="1.2"/>'
            f'<rect x="{_f1(cx0 - 40)}" y="{_f1(ground_y - 96)}" width="18" height="34" rx="8" fill="url(#fx-teal)" stroke="#5A9FA0" stroke-width="1.1"/>'
            f'<rect x="{_f1(cx0 - 9)}" y="{_f1(ground_y - 102)}" width="18" height="40" rx="8" fill="url(#fx-teal)" stroke="#5A9FA0" stroke-width="1.1"/>'
            f'<rect x="{_f1(cx0 + 22)}" y="{_f1(ground_y - 96)}" width="18" height="34" rx="8" fill="url(#fx-teal)" stroke="#5A9FA0" stroke-width="1.1"/>'
            f'<circle cx="{_f1(cx0)}" cy="{_f1(ground_y - 108)}" r="7" fill="url(#fx-gold)"/>'
            f'<path d="M{_f1(cx0 - 14)},{_f1(ground_y - 46)} q14,-22 28,0 v40 h-28 Z" fill="url(#fx-skyTwilight)" opacity="0.55"/>'
            f"</g>"
        )
        # Sandy seafloor with coral fronds
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.35)},{_f1(ground_y - 18)} '
            f"{_f1(x + w * 0.7)},{_f1(ground_y + 6)} T{_f1(x + w - 2)},{_f1(ground_y - 6)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-sand)" stroke="#CFA865" stroke-width="1.3"/>'
        )
        for px, col in [
            (x + 88, "url(#fx-rose)"),
            (x + 210, "url(#fx-red)"),
            (x + w - 96, "url(#fx-rose)"),
        ]:
            out.append(
                f'<g transform="translate({_f1(px)},{_f1(ground_y + 10)})">'
                f'<path d="M0,0 Q-4,-24 -18,-38 M0,0 Q0,-30 4,-46 M0,0 Q6,-22 20,-34" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round"/>'
                '<path d="M0,0 Q-4,-24 -18,-38 M0,0 Q0,-30 4,-46 M0,0 Q6,-22 20,-34" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity="0.35"/>'
                "</g>"
            )
        # Floating bubbles with sheen
        for i in range(9):
            bx = x + 70 + i * (w - 140) / 8
            by = y + 38 + (i * 29) % 128
            br = 5 + (i % 3) * 2.6
            out.append(
                f'<circle cx="{_f1(bx)}" cy="{_f1(by)}" r="{br}" fill="#FFFFFF" fill-opacity="0.35" '
                f'stroke="#7FB9DC" stroke-width="1"/>'
                f'<circle cx="{_f1(bx - br * 0.32)}" cy="{_f1(by - br * 0.34)}" r="{_f1(br * 0.26)}" fill="#FFFFFF" opacity="0.85"/>'
            )

    elif kind == "cozy_tent":
        sky("url(#fx-skyWarm)", 70.0)
        # Fairy string lights along top
        out.append(
            f'<path d="M{_f1(x + 18)},{_f1(y + 26)} Q{_f1(x + w * 0.5)},{_f1(y + 64)} '
            f'{_f1(x + w - 18)},{_f1(y + 26)}" fill="none" stroke="#B08A5C" stroke-width="1.3"/>'
        )
        for i in range(9):
            t = (i + 1) / 10
            lx = x + 18 + t * (w - 36)
            ly = y + 26 + 4 * t * (1 - t) * 28
            col = ["url(#fx-gold)", "url(#fx-rose)", "url(#fx-blue)", "url(#fx-green)"][
                i % 4
            ]
            out.append(
                f'<circle cx="{_f1(lx)}" cy="{_f1(ly + 5)}" r="12" fill="url(#fx-glow)" opacity="0.8"/>'
                f'<circle cx="{_f1(lx)}" cy="{_f1(ly + 5)}" r="5.2" fill="{col}" stroke="#C99B5A" stroke-width="0.9"/>'
                f'<circle cx="{_f1(lx - 1.6)}" cy="{_f1(ly + 3.4)}" r="1.5" fill="#FFFFFF" opacity="0.75"/>'
            )
        # Warm wooden floor & rug
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="url(#fx-wood)" stroke="#B58B58" stroke-width="1.2"/>'
        )
        for lx in (0.3, 0.58, 0.82):
            out.append(
                f'<path d="M{_f1(x + w * lx)},{_f1(ground_y + 6)} V{_f1(y + h - 6)}" stroke="#C49A66" stroke-width="1" opacity="0.5"/>'
            )
        out.append(
            f'<ellipse cx="{_f1(x + w * 0.56)}" cy="{_f1(ground_y + 40)}" rx="120" ry="16" fill="url(#fx-cardPink)" stroke="#D9A7B6" stroke-width="1.1"/>'
        )
        # Play tent on left
        tx = x + 76
        ty = ground_y - 122
        out.append(
            f'<ellipse cx="{_f1(tx + 72)}" cy="{_f1(ty + 128)}" rx="78" ry="11" fill="url(#fx-shadow)"/>'
            f'<polygon points="{_f1(tx)},{_f1(ty + 124)} {_f1(tx + 72)},{_f1(ty)} {_f1(tx + 144)},{_f1(ty + 124)}" '
            f'fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<polygon points="{_f1(tx + 46)},{_f1(ty + 124)} {_f1(tx + 72)},{_f1(ty + 48)} {_f1(tx + 98)},{_f1(ty + 124)}" '
            f'fill="url(#fx-gold)" stroke="#C99B4C" stroke-width="1.2"/>'
            f'<path d="M{_f1(tx + 72)},{_f1(ty + 6)} L{_f1(tx + 72)},{_f1(ty + 48)}" stroke="#C0708C" stroke-width="1.2" opacity="0.5"/>'
            f'<circle cx="{_f1(tx + 72)}" cy="{_f1(ty + 2)}" r="5" fill="url(#fx-gold)" stroke="#C99B4C" stroke-width="0.9"/>'
            f'<path d="M{_f1(tx + 14)},{_f1(ty + 110)} L{_f1(tx + 68)},{_f1(ty + 14)}" stroke="#FFFFFF" stroke-width="1.6" opacity="0.4" stroke-linecap="round"/>'
        )

    elif kind == "animal_town":
        sky("url(#fx-skyAzure)", 70.0)
        # Pastel town houses with graded walls and roofs
        houses = [
            (x + 56, 82, 84, "url(#fx-rose)", "#C0708C", "url(#fx-red)"),
            (x + 148, 74, 98, "url(#fx-gold)", "#C99B4C", "url(#fx-orange)"),
            (x + w - 216, 78, 92, "url(#fx-green)", "#6E9E6A", "url(#fx-leaf)"),
            (x + w - 124, 70, 82, "url(#fx-purple)", "#8D7BC0", "url(#fx-blue)"),
        ]
        for hx, hw, hh, hfill, hst, rfill in houses:
            hy = ground_y - hh + 8
            out.append(
                f'<rect x="{_f1(hx)}" y="{_f1(hy)}" width="{hw}" height="{hh}" rx="6" '
                f'fill="{hfill}" stroke="{hst}" stroke-width="1.3"/>'
                f'<polygon points="{_f1(hx - 6)},{_f1(hy + 2)} {_f1(hx + hw / 2)},{_f1(hy - 26)} '
                f'{_f1(hx + hw + 6)},{_f1(hy + 2)}" fill="{rfill}" stroke="{hst}" stroke-width="1.3" stroke-linejoin="round"/>'
                f'<rect x="{_f1(hx + hw * 0.30)}" y="{_f1(hy + hh * 0.34)}" width="{_f1(hw * 0.26)}" height="{_f1(hh * 0.28)}" rx="3" fill="url(#fx-gold)" stroke="{hst}" stroke-width="0.9"/>'
                f'<rect x="{_f1(hx + hw * 0.58)}" y="{_f1(hy + hh * 0.52)}" width="{_f1(hw * 0.22)}" height="{_f1(hh * 0.48)}" rx="5" fill="url(#fx-bark)" stroke="{hst}" stroke-width="0.9"/>'
            )
        # Cobblestone lane
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="url(#fx-hillBlue)" stroke="#9FB4CE" stroke-width="1.2"/>'
        )
        for i in range(7):
            out.append(
                f'<ellipse cx="{_f1(x + 80 + i * (w - 160) / 6)}" cy="{_f1(ground_y + 34 + (i % 2) * 12)}" '
                'rx="20" ry="6" fill="#EAF1FB" stroke="#B7C8DC" stroke-width="0.9" opacity="0.9"/>'
            )

    elif kind == "zodiac_market":
        sky("url(#fx-skyDusk)", 70.0)
        # Red festival lanterns along top
        out.append(
            f'<path d="M{_f1(x + 40)},{_f1(y + 22)} Q{_f1(x + w * 0.5)},{_f1(y + 46)} {_f1(x + w - 40)},{_f1(y + 22)}" '
            'fill="none" stroke="#B08A5C" stroke-width="1.3"/>'
        )
        for i in range(6):
            lx = x + 100 + i * (w - 200) / 5
            ly = y + 52 + (i % 2) * 8
            out.append(
                _lantern(
                    lx,
                    ly,
                    0.92,
                    "red" if i % 2 == 0 else "gold",
                    string_top=y + 28 - ly,
                )
            )
        # Market stall stripes on the sides
        for sx, col in [(x + 66, "url(#fx-red)"), (x + w - 156, "url(#fx-gold)")]:
            out.append(
                f'<g opacity="0.92"><rect x="{_f1(sx)}" y="{_f1(ground_y - 52)}" width="90" height="56" rx="6" fill="url(#fx-cardWarm)" stroke="#C99B6A" stroke-width="1.2"/>'
                f'<path d="M{_f1(sx - 8)},{_f1(ground_y - 52)} L{_f1(sx + 45)},{_f1(ground_y - 80)} L{_f1(sx + 98)},{_f1(ground_y - 52)} Z" fill="{col}" stroke="#B7794E" stroke-width="1.2"/></g>'
            )
        # Warm stone courtyard floor
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="url(#fx-sand)" stroke="#C9A468" stroke-width="1.2"/>'
        )
        for gx in (0.25, 0.5, 0.75):
            out.append(
                f'<path d="M{_f1(x + w * gx)},{_f1(ground_y + 4)} V{_f1(y + h - 4)}" stroke="#D4B680" stroke-width="1" opacity="0.55"/>'
            )

    elif kind == "starlight_bed":
        sky("url(#fx-skyWarm)", 70.0)
        # Starry bedroom window between the bubbles
        wx, wy = x + w * 0.5 - 64, y + 22
        out.append(
            f'<rect x="{_f1(wx - 8)}" y="{_f1(wy - 8)}" width="144" height="126" rx="16" fill="url(#fx-wood)" stroke="#B58B58" stroke-width="1.4"/>'
            f'<rect x="{_f1(wx)}" y="{_f1(wy)}" width="128" height="110" rx="10" fill="url(#fx-skyTwilight)" stroke="#9A7448" stroke-width="1.2"/>'
            f'<circle cx="{_f1(wx + 36)}" cy="{_f1(wy + 32)}" r="24" fill="url(#fx-glow)" opacity="0.85"/>'
            f'<circle cx="{_f1(wx + 36)}" cy="{_f1(wy + 32)}" r="12" fill="url(#fx-moon)"/>'
            + _sparkle(wx + 92, wy + 30, 6.5, "#FFF3C4", "#E7C870")
            + _sparkle(wx + 86, wy + 78, 5, "#FFF3C4", "#E7C870")
            + f'<path d="M{_f1(wx + 64)},{_f1(wy)} V{_f1(wy + 110)} M{_f1(wx)},{_f1(wy + 55)} H{_f1(wx + 128)}" stroke="#C49A66" stroke-width="2.2"/>'
            # Curtains
            f'<path d="M{_f1(wx - 12)},{_f1(wy - 10)} Q{_f1(wx + 10)},{_f1(wy + 40)} {_f1(wx - 6)},{_f1(wy + 96)} L{_f1(wx - 26)},{_f1(wy + 96)} Q{_f1(wx - 30)},{_f1(wy + 36)} {_f1(wx - 30)},{_f1(wy - 12)} Z" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.1"/>'
            f'<path d="M{_f1(wx + 140)},{_f1(wy - 10)} Q{_f1(wx + 118)},{_f1(wy + 40)} {_f1(wx + 134)},{_f1(wy + 96)} L{_f1(wx + 154)},{_f1(wy + 96)} Q{_f1(wx + 158)},{_f1(wy + 36)} {_f1(wx + 158)},{_f1(wy - 12)} Z" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.1"/>'
        )
        # Warm bedside nightlamp on the right
        out.append(
            f'<circle cx="{_f1(x + w - 92)}" cy="{_f1(ground_y - 40)}" r="30" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w - 92)}" cy="{_f1(ground_y - 40)}" r="13" fill="url(#fx-gold)" stroke="#C99B4C" stroke-width="1.1"/>'
            f'<rect x="{_f1(x + w - 98)}" y="{_f1(ground_y - 27)}" width="12" height="24" rx="4" fill="url(#fx-bark)" stroke="#8F6646" stroke-width="1"/>'
        )
        # Soft patchwork quilt
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 18)} '
            f'{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-cardPink)" stroke="#D9A7B6" stroke-width="1.2"/>'
        )
        for i in range(6):
            qx = x + 60 + i * (w - 120) / 5
            out.append(
                f'<rect x="{_f1(qx - 18)}" y="{_f1(ground_y + 22 + (i % 2) * 14)}" width="36" height="26" rx="6" '
                f'fill="{["url(#fx-rose)", "url(#fx-cream)", "url(#fx-blue)"][i % 3]}" stroke="#D9A7B6" stroke-width="0.9" opacity="0.85"/>'
            )

    elif kind == "lantern_festival":
        sky("url(#fx-skyFestival)", 70.0)
        # Glowing full moon in the open center sky
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 64)}" r="46" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 64)}" r="25" fill="url(#fx-moon)" stroke="#DDA947" stroke-width="1.2"/>'
        )
        for i in range(8):
            out.append(
                _sparkle(
                    x + 80 + i * (w - 160) / 7,
                    y + 30 + (i * 41) % 70,
                    3.4 + (i % 2),
                    "#FFF3C4",
                    "#E7C870",
                )
            )
        # Festive lantern garland
        out.append(
            f'<path d="M{_f1(x + 40)},{_f1(y + 20)} Q{_f1(x + w * 0.5)},{_f1(y + 150)} {_f1(x + w - 40)},{_f1(y + 20)}" '
            'fill="none" stroke="#8A6A52" stroke-width="1.4" opacity="0.8"/>'
        )
        for i in range(5):
            lx = x + 150 + i * (w - 300) / 4
            ly = y + 116 + abs(i - 2) * 8
            out.append(_lantern(lx, ly, 1.0, "red" if i % 2 == 0 else "gold"))
        # Distant rooftops
        for i in range(4):
            rx_ = x + 60 + i * (w - 120) / 3
            out.append(
                f'<path d="M{_f1(rx_ - 50)},{_f1(ground_y)} L{_f1(rx_)},{_f1(ground_y - 46)} L{_f1(rx_ + 50)},{_f1(ground_y)} Z" '
                'fill="url(#fx-dark)" opacity="0.35"/>'
            )
        # Warm stone courtyard floor
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="url(#fx-sand)" stroke="#C9A468" stroke-width="1.2"/>'
        )

    elif kind == "ancient_sky":
        sky("url(#fx-skyDawn)", 70.0)
        scx, scy = x + w * 0.5, y + 84
        out.append(
            f'<circle cx="{_f1(scx)}" cy="{_f1(scy)}" r="70" fill="url(#fx-glow)"/>'
        )
        out.append(
            f'<circle cx="{_f1(scx)}" cy="{_f1(scy)}" r="30" fill="url(#fx-sun)" stroke="#E2A940" stroke-width="1.4"/>'
        )
        for ang_deg in range(0, 360, 45):
            rad = math.radians(ang_deg)
            out.append(
                f'<line x1="{_f1(scx + 38 * math.cos(rad))}" y1="{_f1(scy + 38 * math.sin(rad))}" '
                f'x2="{_f1(scx + 50 * math.cos(rad))}" y2="{_f1(scy + 50 * math.sin(rad))}" '
                'stroke="#F2B84A" stroke-width="2.2" stroke-linecap="round"/>'
            )
        # Five-color auspicious clouds
        for idx, grad in enumerate(
            [
                "url(#fx-rose)",
                "url(#fx-gold)",
                "url(#fx-green)",
                "url(#fx-blue)",
                "url(#fx-purple)",
            ]
        ):
            fx = x + 130 + idx * (w - 260) / 4
            fy = ground_y - 100 + (idx % 2) * 18
            out.append(
                f'<g transform="translate({_f1(fx)},{_f1(fy)})" opacity="0.85">'
                f'<ellipse cx="0" cy="0" rx="26" ry="10" fill="{grad}" stroke="#E4C8A8" stroke-width="0.9"/>'
                '<path d="M-18,4 Q0,8 18,4" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity="0.55"/></g>'
            )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.35)},{_f1(ground_y - 22)} '
            f"{_f1(x + w * 0.68)},{_f1(ground_y)} Q{_f1(x + w * 0.85)},{_f1(ground_y + 10)} "
            f'{_f1(x + w - 2)},{_f1(ground_y - 6)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-hill2)" stroke="#7FAE70" stroke-width="1.3"/>'
        )

    elif kind == "bamboo_garden":
        sky("url(#fx-skyMint)", 70.0)
        # Bamboo stalks on the left & right edges (clamped inside frame top)
        max_bh = max(140.0, ground_y - y + 4.0)
        for bx, bh_raw in [
            (x + 58, 300),
            (x + 88, 262),
            (x + w - 88, 266),
            (x + w - 58, 306),
        ]:
            bh_ = min(bh_raw, max_bh)
            out.append(
                f'<rect x="{_f1(bx - 5)}" y="{_f1(ground_y + 10 - bh_)}" width="10" height="{bh_}" rx="5" '
                'fill="url(#fx-bamboo)" stroke="#4E8650" stroke-width="1.1"/>'
                f'<path d="M{_f1(bx - 5)},{_f1(ground_y - bh_ * 0.72)} h10 M{_f1(bx - 5)},{_f1(ground_y - bh_ * 0.46)} h10 M{_f1(bx - 5)},{_f1(ground_y - bh_ * 0.22)} h10" stroke="#3F6E44" stroke-width="1.4" opacity="0.75"/>'
                f'<path d="M{_f1(bx + 4)},{_f1(ground_y - bh_ * 0.66)} q16,-10 26,-8 q-8,12 -26,10 M{_f1(bx - 4)},{_f1(ground_y - bh_ * 0.4)} q-16,-8 -24,-4 q8,10 24,6" fill="url(#fx-leaf)" stroke="#4E8650" stroke-width="0.9"/>'
            )
        # Floating peach blossoms
        for i in range(6):
            px = x + 156 + i * (w - 312) / 5
            py = y + 50 + (i % 3) * 28
            out.append(_flower(px, py, 0.85, "url(#fx-rose)"))
        # Rolled bamboo fence mid-ground
        out.append(
            f'<path d="M{_f1(x + w * 0.34)},{_f1(ground_y)} v-44 M{_f1(x + w * 0.38)},{_f1(ground_y)} v-48 M{_f1(x + w * 0.42)},{_f1(ground_y)} v-44 M{_f1(x + w * 0.60)},{_f1(ground_y)} v-46 M{_f1(x + w * 0.64)},{_f1(ground_y)} v-50 M{_f1(x + w * 0.68)},{_f1(ground_y)} v-44" stroke="#7FAE72" stroke-width="3.4" stroke-linecap="round" opacity="0.6"/>'
            f'<path d="M{_f1(x + w * 0.32)},{_f1(ground_y - 30)} H{_f1(x + w * 0.44)} M{_f1(x + w * 0.58)},{_f1(ground_y - 32)} H{_f1(x + w * 0.70)}" stroke="#6E9E66" stroke-width="2.4" stroke-linecap="round" opacity="0.6"/>'
        )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 20)} '
            f'{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            'fill="url(#fx-hill2)" stroke="#7FAE70" stroke-width="1.3"/>'
        )

    elif kind == "magic_kitchen":
        sky("url(#fx-skyWarm)", 70.0)
        # Checkered bunting in the open middle sky
        out.append(
            f'<path d="M{_f1(x + w * 0.5 - 140)},{_f1(y + 14)} Q{_f1(x + w * 0.5)},{_f1(y + 30)} {_f1(x + w * 0.5 + 140)},{_f1(y + 14)}" fill="none" stroke="#B08A5C" stroke-width="1.2"/>'
        )
        for i in range(7):
            bx = x + w * 0.5 - 122 + i * 36
            grad = [
                "url(#fx-gold)",
                "url(#fx-rose)",
                "url(#fx-blue)",
                "url(#fx-green)",
            ][i % 4]
            out.append(
                f'<polygon points="{_f1(bx)},{_f1(y + 21)} {_f1(bx + 28)},{_f1(y + 21)} {_f1(bx + 14)},{_f1(y + 46)}" '
                f'fill="{grad}" stroke="#C99B6A" stroke-width="1"/>'
            )
        # Shelf with jars on the right, small window on the left
        out.append(
            f'<rect x="{_f1(x + 54)}" y="{_f1(y + 60)}" width="86" height="66" rx="8" fill="url(#fx-skyAzure)" stroke="url(#fx-wood)" stroke-width="4"/>'
            f'<path d="M{_f1(x + 97)},{_f1(y + 62)} V{_f1(y + 124)} M{_f1(x + 56)},{_f1(y + 93)} H{_f1(x + 138)}" stroke="#D3B38A" stroke-width="2"/>'
        )
        out.append(
            f'<rect x="{_f1(x + w - 160)}" y="{_f1(ground_y - 118)}" width="110" height="8" rx="4" fill="url(#fx-wood)" stroke="#B58B58" stroke-width="1"/>'
            f'<rect x="{_f1(x + w - 150)}" y="{_f1(ground_y - 140)}" width="22" height="22" rx="5" fill="url(#fx-gold)" stroke="#C99B4C" stroke-width="1"/>'
            f'<rect x="{_f1(x + w - 118)}" y="{_f1(ground_y - 146)}" width="20" height="28" rx="5" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1"/>'
            f'<rect x="{_f1(x + w - 88)}" y="{_f1(ground_y - 138)}" width="24" height="20" rx="5" fill="url(#fx-teal)" stroke="#5FA39A" stroke-width="1"/>'
        )
        # Warm wooden dining floor & tablecloth strip
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 4)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y + 2)}" '
            f'rx="12" fill="url(#fx-wood)" stroke="#B58B58" stroke-width="1.2"/>'
        )
        for lx in (0.22, 0.5, 0.78):
            out.append(
                f'<path d="M{_f1(x + w * lx)},{_f1(ground_y + 2)} V{_f1(y + h - 4)}" stroke="#C49A66" stroke-width="1" opacity="0.5"/>'
            )
        out.append(
            f'<path d="M{_f1(x + w * 0.3)},{_f1(ground_y - 2)} H{_f1(x + w * 0.7)} V{_f1(ground_y + 14)} H{_f1(x + w * 0.3)} Z" '
            'fill="url(#fx-cardPink)" stroke="#D9A7B6" stroke-width="1" opacity="0.85"/>'
        )

    elif kind == "tropical_island":
        sky("url(#fx-skyAzure)", 70.0)
        # Sun with halo
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 60)}" r="52" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 60)}" r="24" fill="url(#fx-sun)" stroke="#E2A940" stroke-width="1.2"/>'
        )
        # Sea band with wave lines
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 38)}" width="{_f1(w - 4)}" height="44" fill="url(#fx-water)"/>'
        )
        for i in range(5):
            wx_ = x + 70 + i * (w - 140) / 4
            out.append(
                f'<path d="M{_f1(wx_ - 16)},{_f1(ground_y - 20)} q8,-5 16,0 t16,0" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" opacity="0.6"/>'
            )
        # Coconut palm on the left
        px = x + 86
        out.append(
            f'<g transform="translate({_f1(px)},{_f1(ground_y + 4)})">'
            '<path d="M0,0 Q-10,-56 -2,-112" fill="none" stroke="#9A7048" stroke-width="9" stroke-linecap="round"/>'
            '<path d="M0,0 Q-10,-56 -2,-112" fill="none" stroke="url(#fx-bark)" stroke-width="6.4" stroke-linecap="round"/>'
            '<path d="M-2,-112 Q-46,-130 -70,-104 Q-40,-108 -8,-100 M-2,-112 Q40,-136 72,-116 Q40,-114 4,-102 M-2,-112 Q-16,-152 14,-156 Q6,-134 4,-110 M-2,-112 Q-46,-150 -66,-136 Q-34,-130 -6,-106" fill="url(#fx-leaf)" stroke="#4E8650" stroke-width="1.1"/>'
            '<circle cx="-8" cy="-102" r="5" fill="url(#fx-bark)"/><circle cx="6" cy="-100" r="5" fill="url(#fx-bark)"/>'
            "</g>"
        )
        # Golden sandbar
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 2)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 20)} '
            f"{_f1(x + w - 2)},{_f1(ground_y + 2)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="url(#fx-sand)" stroke="#D0A75E" stroke-width="1.3"/>'
        )

    elif kind == "rose_castle":
        sky("url(#fx-skyRose)", 70.0)
        # Arched golden storybook window
        wx = x + w * 0.5
        out.append(
            f'<path d="M{_f1(wx - 50)},{_f1(ground_y)} L{_f1(wx - 50)},{_f1(y + 74)} '
            f'A50,50 0 0,1 {_f1(wx + 50)},{_f1(y + 74)} L{_f1(wx + 50)},{_f1(ground_y)} Z" '
            'fill="url(#fx-gold)" stroke="#C99B4C" stroke-width="1.4" opacity="0.75"/>'
            f'<path d="M{_f1(wx)},{_f1(y + 30)} V{_f1(ground_y)} M{_f1(wx - 48)},{_f1(y + 110)} H{_f1(wx + 48)}" stroke="#E2C07A" stroke-width="2" opacity="0.75"/>'
        )
        # Rose bushes left & right with gradient blooms
        for bx, s in [(x + 96, 1.15), (x + w - 96, 1.05)]:
            out.append(_bush(bx, ground_y + 4, s))
            for dx, dy in [(-14, -22), (12, -16), (0, -32)]:
                out.append(
                    f'<circle cx="{_f1(bx + dx * s)}" cy="{_f1(ground_y + 4 + dy * s)}" r="6.5" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="0.9"/>'
                    f'<circle cx="{_f1(bx + dx * s - 1.8)}" cy="{_f1(ground_y + 4 + dy * s - 1.8)}" r="2.2" fill="#FFFFFF" opacity="0.55"/>'
                )
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="url(#fx-cardPink)" stroke="#D9A7B6" stroke-width="1.2"/>'
        )

    elif kind == "savanna_sunset":
        sky("url(#fx-skySunset)", 70.0)
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(ground_y - 42)}" r="92" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(ground_y - 42)}" r="42" fill="url(#fx-sun)" stroke="#DE9E3E" stroke-width="1.4"/>'
        )
        # Acacia tree silhouette on the right
        ax = x + w * 0.8
        out.append(
            f'<path d="M{_f1(ax)},{_f1(ground_y + 4)} Q{_f1(ax - 8)},{_f1(ground_y - 40)} {_f1(ax - 2)},{_f1(ground_y - 76)} '
            f"M{_f1(ax - 2)},{_f1(ground_y - 70)} Q{_f1(ax - 34)},{_f1(ground_y - 92)} {_f1(ax - 54)},{_f1(ground_y - 90)} "
            f'M{_f1(ax - 2)},{_f1(ground_y - 74)} Q{_f1(ax + 30)},{_f1(ground_y - 96)} {_f1(ax + 52)},{_f1(ground_y - 92)}" '
            'fill="none" stroke="#8A5A3A" stroke-width="5" stroke-linecap="round" opacity="0.85"/>'
            f'<ellipse cx="{_f1(ax - 26)}" cy="{_f1(ground_y - 96)}" rx="42" ry="13" fill="url(#fx-leaf)" opacity="0.7"/>'
            f'<ellipse cx="{_f1(ax + 24)}" cy="{_f1(ground_y - 98)}" rx="40" ry="12" fill="url(#fx-leaf)" opacity="0.7"/>'
        )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 26)} '
            f"{_f1(x + w - 2)},{_f1(ground_y + 4)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="url(#fx-sand)" stroke="#D0A75E" stroke-width="1.3"/>'
        )

    elif kind == "lantern_sky":
        sky("url(#fx-skyLavender)", 70.0)
        for lx, ly in [
            (w * 0.36, 62),
            (w * 0.5, 42),
            (w * 0.64, 68),
            (w * 0.44, 108),
            (w * 0.57, 112),
        ]:
            out.append(_lantern(x + lx, y + ly + 4, 0.82 if ly < 80 else 0.68, "gold"))
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 16)} '
            f"{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="url(#fx-hillBlue)" stroke="#9FB4CE" stroke-width="1.3"/>'
        )
        for i in range(4):
            out.append(
                _cloud(x + 110 + i * (w - 220) / 3, y + 150 + (i % 2) * 18, 0.6, 0.75)
            )

    else:  # rainbow_forest, park_meadow, meadow
        sky("url(#fx-skyDay)", 70.0)
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 56)}" r="64" fill="url(#fx-glow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 56)}" r="23" fill="url(#fx-sun)" stroke="#E2A940" stroke-width="1.3"/>'
        )
        out.append(_cloud(x + w * 0.28, y + 56, 0.95))
        out.append(_cloud(x + w * 0.68, y + 68, 0.8, 0.9))
        # Distant pastel hills behind the meadow
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 6)} Q{_f1(x + w * 0.22)},{_f1(ground_y - 66)} '
            f"{_f1(x + w * 0.48)},{_f1(ground_y - 14)} Q{_f1(x + w * 0.76)},{_f1(ground_y - 72)} "
            f'{_f1(x + w - 2)},{_f1(ground_y - 18)} L{_f1(x + w - 2)},{_f1(ground_y + 20)} L{_f1(x + 2)},{_f1(ground_y + 20)} Z" '
            'fill="url(#fx-hill1)" stroke="#B7D2A0" stroke-width="1.1" opacity="0.9"/>'
        )
        if kind == "rainbow_forest":
            for idx, col in enumerate(
                ["#F6A79A", "#FAD58A", "#A8DCB4", "#A6CDF4", "#C7BCF2"]
            ):
                rr = 208 - idx * 8
                out.append(
                    f'<path d="M{_f1(x + w * 0.5 - rr)},{_f1(ground_y + 10)} '
                    f'A{rr},{rr - 55} 0 0,1 {_f1(x + w * 0.5 + rr)},{_f1(ground_y + 10)}" '
                    f'fill="none" stroke="{col}" stroke-width="5" opacity="0.42"/>'
                )
        out.append(_hill(x, ground_y, 2, w, "url(#fx-hill2)", "#7FAE70", 1.3))
        out.append(_tree(x + 104, ground_y - 18, 1.0))
        out.append(_bush(x + w - 76, ground_y - 4, 1.0))

    # Universal quiet foreground: tiny flowers, snow puffs or night sparkles along the bottom edge
    is_night = kind in (
        "moon_palace",
        "starlight_bed",
        "lantern_festival",
        "lantern_sky",
        "ancient_sky",
    )
    is_snow = kind == "snow_castle"
    petals = [
        "url(#fx-rose)",
        "url(#fx-gold)",
        "url(#fx-red)",
        "url(#fx-purple)",
        "url(#fx-orange)",
        "url(#fx-blue)",
    ]
    for idx in range(6):
        fx = x + 40 + idx * (w - 80) / 5 + rng.uniform(-8, 8)
        fy = y + h - 20 - (idx % 2) * 12 + rng.uniform(-3, 3)
        if is_night:
            out.append(_sparkle(fx, fy - 140, 3.0 + (idx % 2), "#FFF3C4", "#E7C870"))
        elif is_snow:
            out.append(
                f'<circle cx="{_f1(fx)}" cy="{_f1(fy)}" r="3.0" fill="url(#fx-white)" stroke="#B7CBE2" stroke-width="0.8"/>'
            )
        else:
            out.append(_flower(fx, fy, 0.8 + (idx % 3) * 0.12, petals[idx]))

    return out


# ---------------- Hand-drawn Cute Storybook Characters ---------------- #

SKIN_LINE = "#DDA283"


def _lid_path(x: float, cy: float, rx: float, ry: float) -> str:
    """Upper lid that hugs the top of the iris (see the finalized animal eye formula)."""
    m = 1.0 if x >= 0 else -1.0

    def a(k: float) -> str:
        return _f1(x + m * k * rx / 9.5)

    def b(k: float) -> str:
        return _f1(cy + k * ry / 11.0)

    return (
        f"M{a(-9.5)},{b(-4.5)} Q{a(-5)},{b(-13)} {a(1.5)},{b(-12.5)} "
        f"Q{a(9)},{b(-11.5)} {a(11.5)},{b(-3)}"
    )


def _eye(
    x: float, y: float, rx: float, ry: float, lid: str, lw: float = 1.6
) -> list[str]:
    """Open eye: iris gradient, top-left highlight, small bounce light, lid hugging the iris top."""
    return [
        f'<ellipse cx="{_f1(x)}" cy="{_f1(y)}" rx="{_f1(rx)}" ry="{_f1(ry)}" fill="url(#xg-iris)"/>',
        f'<circle cx="{_f1(x + rx * 0.34)}" cy="{_f1(y - ry * 0.40)}" r="{_f1(max(1.2, rx * 0.34))}" fill="#FFFFFF"/>',
        f'<circle cx="{_f1(x - rx * 0.30)}" cy="{_f1(y + ry * 0.34)}" r="{_f1(max(0.6, rx * 0.16))}" fill="#FFFFFF" opacity="0.85"/>',
        f'<path d="{_lid_path(x, y, rx, ry)}" stroke="{lid}" stroke-width="{_f1(lw)}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
    ]


def _furry(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    grad: str,
    dark: str,
    light: str,
    seed: str,
    n: int = 26,
) -> str:
    """Fur tuft: graded ellipse, soft outline, top-left highlights and bottom-right shade strokes."""
    rng = _rng("porter", seed)
    hi = []
    sh = []
    for i in range(n):
        t = rng.uniform(0, math.tau)
        q = math.sqrt(rng.uniform(0.05, 0.92))
        x = cx + math.cos(t) * rx * q
        y = cy + math.sin(t) * ry * q
        dx = ((x - cx) / rx) * 3.2
        seg = f"M{_f1(x)},{_f1(y)} q{_f1(dx * 0.4)},2 {_f1(dx)},{_f1(2.6 + rng.uniform(0, 2.2))}"
        lit = (x - cx) / rx * -0.6 + (y - cy) / ry * -0.8 > 0.1
        (hi if lit else sh).append(seg)
    return (
        f'<g><ellipse cx="{_f1(cx)}" cy="{_f1(cy)}" rx="{_f1(rx)}" ry="{_f1(ry)}" fill="url(#{grad})" '
        f'stroke="{dark}" stroke-width="1.5"/>'
        f'<g fill="none" stroke-linecap="round" stroke-width="1.1">'
        f'<path d="{"".join(hi)}" stroke="{light}" opacity="0.6"/>'
        f'<path d="{"".join(sh)}" stroke="{dark}" opacity="0.35"/></g></g>'
    )


def _label_pill(label: str) -> list[str]:
    lw = max(60, _text_w(label, 12.5) + 22)
    return [
        (
            f'<rect x="{_f1(-lw / 2 + 1.5)}" y="13.5" width="{_f1(lw)}" height="23" rx="11.5" fill="#BBA98E" opacity="0.35"/>'
            f'<rect x="{_f1(-lw / 2)}" y="12" width="{_f1(lw)}" height="23" rx="11.5" fill="url(#fx-white)" stroke="{PAPER_BORDER}" stroke-width="1.2"/>'
        ),
        (
            f'<text x="0" y="28" text-anchor="middle" font-family="{FONT_HAND}" font-size="12.5" '
            f'font-weight="700" fill="{INK}">{escape(label)}</text>'
        ),
    ]


def _ground_shadow(rx: float = 34, ry: float = 8.5) -> str:
    return (
        f'<ellipse cx="0" cy="5" rx="{_f1(rx)}" ry="{_f1(ry)}" fill="url(#fx-shadow)"/>'
    )


def _hair_sheen(d: str, color: str, w: float = 2.8, op: float = 0.55) -> str:
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{_f1(w)}" stroke-linecap="round" opacity="{op}"/>'


def _furry_fine(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    grad: str,
    dark: str,
    light: str,
    seed: str,
    hairs: int = 90,
    rot: float = 0.0,
) -> str:
    """Fine-scale furry body part ported from little/fine.js (edge tufts + inner hairs)."""
    rng = _rng("finefur", seed)
    steps = max(14, round((rx + ry) * 0.5))
    edge = []
    for i in range(steps):
        t = (i / steps) * math.tau + rng.uniform(0, 0.04)
        c, s = math.cos(t), math.sin(t)
        k = 2.6 + rng.uniform(0, 3.2)
        edge.append(
            f"M{_f1(cx + c * (rx - 2.5))},{_f1(cy + s * (ry - 2.5))}"
            f"q{_f1(c * k)},{_f1(s * k)} {_f1(c * k + 1.3 * s)},{_f1(s * k + 2.1)}"
        )
    dark_s: list[str] = []
    light_s: list[str] = []
    for _ in range(hairs):
        t = rng.uniform(0, math.tau)
        q = math.sqrt(rng.uniform(0.02, 1.0)) * 0.92
        x = cx + math.cos(t) * rx * q
        y = cy + math.sin(t) * ry * q
        dx = ((x - cx) / rx) * 4.5
        seg = f"M{_f1(x)},{_f1(y)}q{_f1(dx * 0.4)},3.6 {_f1(dx)},{_f1(6.2 + rng.uniform(0, 3.6))}"
        if y > cy + ry * 0.15 or rng.random() < 0.35:
            dark_s.append(seg)
        else:
            light_s.append(seg)
    tf = f' transform="rotate({_f1(rot)} {_f1(cx)} {_f1(cy)})"' if rot else ""
    return (
        f"<g{tf}>"
        f'<path d="{"".join(edge)}" stroke="{dark}" stroke-width="2.2" fill="none" stroke-linecap="round" opacity="0.72"/>'
        f'<ellipse cx="{_f1(cx)}" cy="{_f1(cy)}" rx="{_f1(rx)}" ry="{_f1(ry)}" fill="url(#{grad})"/>'
        f'<g fill="none" stroke-linecap="round" stroke-width="1.4">'
        f'<path d="{"".join(dark_s)}" stroke="{dark}" opacity="0.35"/>'
        f'<path d="{"".join(light_s)}" stroke="{light}" opacity="0.58"/></g></g>'
    )


def _person_eyes_fine(dx: float, y: float, k: float, line: str) -> str:
    """Open eyes ported verbatim from little/fine.js personEyes (lid hugs top of iris)."""
    parts = []
    for m in (-1, 1):
        parts.append(
            f'<g transform="translate({_f1(m * dx)},{_f1(y)}) scale({_f1(k)})">'
            '<ellipse rx="8" ry="9.6" fill="url(#xg-iris)"/>'
            f'<path d="M{_f1(m * -8.6)},-3.5 Q{_f1(m * -5)},-11.8 {_f1(m * 1.5)},-11 '
            f'Q{_f1(m * 7.5)},-10 {_f1(m * 9.4)},-3.4" stroke="{line}" stroke-width="2.4" '
            'fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="2.6" cy="-3.8" r="3.1" fill="#FFFFFF"/>'
            '<circle cx="-2.8" cy="3.4" r="1.5" fill="#FFFFFF" opacity="0.85"/></g>'
        )
    return "".join(parts)


def _soft_head(
    cy: float = -69.0,
    rx: float = 19.5,
    ry: float = 20.5,
    *,
    fill: str = "url(#xg-face)",
    stroke: str = SKIN_LINE,
    neck_top: float | None = None,
    neck_bot: float | None = None,
    ears: bool = True,
) -> list[str]:
    """Soft storybook oval-cheek head (not a compass circle), with subtle ears and tucked neck."""
    top = cy - ry
    bot = cy + ry
    mid = cy - ry * 0.1
    cheek_y = cy + ry * 0.45
    chin_x = rx * 0.62
    out: list[str] = []
    if neck_bot is not None:
        nt = neck_top if neck_top is not None else bot - 5.0
        nw = min(6.2, rx * 0.30)
        out.append(
            f'<path d="M{_f1(-nw)},{_f1(nt)} V{_f1(neck_bot)} '
            f'Q0,{_f1(neck_bot + 4.5)} {_f1(nw)},{_f1(neck_bot)} V{_f1(nt)}Z" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.05"/>'
            f'<path d="M{_f1(-nw + 0.5)},{_f1(nt + 3.5)} Q0,{_f1(nt + 7.5)} {_f1(nw - 0.5)},{_f1(nt + 3.5)} '
            f'V{_f1(nt)} H{_f1(-nw + 0.5)}Z" fill="#DF9E7E" opacity="0.38"/>'
        )
    if ears:
        er = max(3.2, rx * 0.18)
        ey = cy + ry * 0.14
        out.append(
            f'<ellipse cx="{_f1(-rx + 0.5)}" cy="{_f1(ey)}" rx="{_f1(er * 0.85)}" ry="{_f1(er)}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.15"/>'
            f'<ellipse cx="{_f1(rx - 0.5)}" cy="{_f1(ey)}" rx="{_f1(er * 0.85)}" ry="{_f1(er)}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.15"/>'
        )
    # Tapered soft cheeks and gentle chin curve matching little-books people style
    out.append(
        f'<path d="M{_f1(-rx)},{_f1(mid)} '
        f"Q{_f1(-rx)},{_f1(top)} 0,{_f1(top)} "
        f"Q{_f1(rx)},{_f1(top)} {_f1(rx)},{_f1(mid)} "
        f"Q{_f1(rx * 1.02)},{_f1(cheek_y)} {_f1(chin_x)},{_f1(bot - 2.6)} "
        f"Q{_f1(rx * 0.28)},{_f1(bot + 0.8)} 0,{_f1(bot + 0.8)} "
        f"Q{_f1(-rx * 0.28)},{_f1(bot + 0.8)} {_f1(-chin_x)},{_f1(bot - 2.6)} "
        f'Q{_f1(-rx * 1.02)},{_f1(cheek_y)} {_f1(-rx)},{_f1(mid)}Z" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1.25"/>'
    )
    return out


def _soft_bangs(
    cy: float,
    rx: float,
    ry: float,
    fill: str,
    stroke: str,
    sheen: str = "#B48A74",
    *,
    part: str = "center",
) -> list[str]:
    """Layered storybook fringe with natural wisps and top-left highlight."""
    top = cy - ry - 3.0
    side = cy - ry * 0.05
    w = rx + 2.2
    if part == "side":
        d = (
            f"M{_f1(-w)},{_f1(side + 3)} Q{_f1(-w - 3)},{_f1(top)} 0,{_f1(top - 1.5)} "
            f"Q{_f1(w + 3)},{_f1(top)} {_f1(w)},{_f1(side + 3)} "
            f"Q{_f1(w * 0.82)},{_f1(cy - ry * 0.48)} {_f1(rx * 0.35)},{_f1(cy - ry * 0.80)} "
            f"Q{_f1(rx * 0.05)},{_f1(cy - ry * 0.38)} {_f1(-rx * 0.55)},{_f1(cy - ry * 0.26)} "
            f"Q{_f1(-w * 0.85)},{_f1(cy - ry * 0.16)} {_f1(-w)},{_f1(side + 3)}Z"
        )
    elif part == "short":
        d = (
            f"M{_f1(-w + 1)},{_f1(side - 2)} Q{_f1(-w - 1)},{_f1(top)} 0,{_f1(top - 1)} "
            f"Q{_f1(w + 1)},{_f1(top)} {_f1(w - 1)},{_f1(side - 2)} "
            f"Q{_f1(rx * 0.72)},{_f1(cy - ry * 0.42)} {_f1(rx * 0.34)},{_f1(cy - ry * 0.36)} "
            f"Q{_f1(rx * 0.20)},{_f1(cy - ry * 0.56)} {_f1(rx * 0.08)},{_f1(cy - ry * 0.34)} "
            f"Q{_f1(-rx * 0.22)},{_f1(cy - ry * 0.30)} {_f1(-rx * 0.46)},{_f1(cy - ry * 0.46)} "
            f"Q{_f1(-rx * 0.78)},{_f1(cy - ry * 0.36)} {_f1(-w + 1)},{_f1(side - 2)}Z"
        )
    else:
        d = (
            f"M{_f1(-w)},{_f1(side + 2)} Q{_f1(-w - 2.5)},{_f1(top)} 0,{_f1(top - 1.5)} "
            f"Q{_f1(w + 2.5)},{_f1(top)} {_f1(w)},{_f1(side + 2)} "
            f"Q{_f1(rx * 0.82)},{_f1(cy - ry * 0.42)} {_f1(rx * 0.52)},{_f1(cy - ry * 0.34)} "
            f"Q{_f1(rx * 0.46)},{_f1(cy - ry * 0.54)} {_f1(rx * 0.30)},{_f1(cy - ry * 0.34)} "
            f"Q0,{_f1(cy - ry * 0.30)} {_f1(-rx * 0.22)},{_f1(cy - ry * 0.52)} "
            f"Q{_f1(-rx * 0.38)},{_f1(cy - ry * 0.32)} {_f1(-rx * 0.76)},{_f1(cy - ry * 0.38)} "
            f"Q{_f1(-w * 0.90)},{_f1(cy - ry * 0.14)} {_f1(-w)},{_f1(side + 2)}Z"
        )
    return [
        f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="1.2" stroke-linejoin="round"/>',
        _hair_sheen(
            f"M{_f1(-rx * 0.62)},{_f1(cy - ry * 0.66)} Q{_f1(-rx * 0.28)},{_f1(cy - ry * 0.86)} {_f1(rx * 0.08)},{_f1(cy - ry * 0.84)}",
            sheen,
            2.0,
            0.55,
        ),
    ]


def _story_face(
    cy: float,
    spread: float = 7.4,
    *,
    eye_rx: float = 3.2,
    eye_ry: float = 4.0,
    lid: str = "#5A3C30",
    brow: str = "#7A5442",
    mouth: str = "#B4544C",
    blush_r: float = 4.4,
    open_smile: bool = False,
    brows: bool = True,
) -> list[str]:
    """Gentle storybook human face with expressive eyes, soft brows, blush and warm smile."""
    out: list[str] = []
    if brows:
        for m in (-1, 1):
            bx = m * spread
            out.append(
                f'<path d="M{_f1(bx - m * 3.8)},{_f1(cy - eye_ry - 3.0)} '
                f'Q{_f1(bx)},{_f1(cy - eye_ry - 4.8)} {_f1(bx + m * 3.2)},{_f1(cy - eye_ry - 2.8)}" '
                f'fill="none" stroke="{brow}" stroke-width="1.15" stroke-linecap="round" opacity="0.72"/>'
            )
    out.extend(_eye(-spread, cy, eye_rx, eye_ry, lid, 1.45))
    out.extend(_eye(spread, cy, eye_rx, eye_ry, lid, 1.45))
    out.append(
        f'<circle cx="{_f1(-spread - 4.8)}" cy="{_f1(cy + 5.2)}" r="{_f1(blush_r)}" fill="url(#xg-blush)"/>'
        f'<circle cx="{_f1(spread + 4.8)}" cy="{_f1(cy + 5.2)}" r="{_f1(blush_r)}" fill="url(#xg-blush)"/>'
    )
    out.append(
        f'<path d="M-1.2,{_f1(cy + 3.6)} Q0,{_f1(cy + 4.9)} 1.2,{_f1(cy + 3.6)}" '
        f'fill="none" stroke="{SKIN_LINE}" stroke-width="1.15" stroke-linecap="round"/>'
    )
    if open_smile:
        out.append(
            f'<path d="M-3.8,{_f1(cy + 7.2)} Q0,{_f1(cy + 9.2)} 3.8,{_f1(cy + 7.2)} '
            f'Q2.6,{_f1(cy + 12.2)} 0,{_f1(cy + 12.2)} Q-2.6,{_f1(cy + 12.2)} -3.8,{_f1(cy + 7.2)}Z" '
            f'fill="#C9605A" stroke="{mouth}" stroke-width="1.0" stroke-linejoin="round"/>'
        )
    else:
        out.append(
            f'<path d="M-4.2,{_f1(cy + 7.8)} Q0,{_f1(cy + 11.6)} 4.2,{_f1(cy + 7.8)}" '
            f'fill="none" stroke="{mouth}" stroke-width="1.5" stroke-linecap="round"/>'
        )
    return out


def _xiangxiang(out: list[str]) -> None:
    """Finalized twin-bun Xiangxiang ported verbatim from little/fine.js girlFine('happy')."""
    H, P = "#3F2920", "#DB8580"

    def bun(m: int) -> str:
        return (
            f'<g transform="translate({m * 47},-53)">'
            f'<circle r="22" fill="url(#xg-hairgirl)" stroke="{H}" stroke-width="1.8"/>'
            f'<path d="M-13,-6 Q-2,-18 12,-9 M-15,4 Q-2,-9 15,2 M-10,13 Q0,2 12,11" stroke="{H}" '
            'stroke-width="1.6" fill="none" stroke-linecap="round" opacity="0.45"/>'
            '<path d="M-11,-10 Q-5,-16 3,-16" stroke="#B48A74" stroke-width="3.2" '
            'fill="none" stroke-linecap="round" opacity="0.75"/></g>'
        )

    def tie(m: int) -> str:
        return (
            f'<path d="M{m * 25},-54 Q{m * 36},-47 {m * 53},-31" '
            'stroke="#F0857C" stroke-width="6" fill="none" stroke-linecap="round"/>'
        )

    def leg(m: int) -> str:
        return (
            f'<path d="M{m * 3},126 Q{m * 2},146 {m * 8},149 H{m * 36} Q{m * 44},142 {m * 40},122Z" '
            f'fill="url(#xg-pyjama)" stroke="{P}" stroke-width="2"/>'
            f'<ellipse cx="{m * 24}" cy="152" rx="17" ry="10.5" fill="url(#xg-face)" '
            f'stroke="{SKIN_LINE}" stroke-width="1.8"/>'
            f'<path d="M{m * 14},155 q{m * 3},-5 {m * 7},-1" stroke="{SKIN_LINE}" '
            'stroke-width="1.5" fill="none" stroke-linecap="round"/>'
        )

    def arm(m: int) -> str:
        return (
            f'<g fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8">'
            f'<ellipse cx="{m * 58}" cy="114" rx="9.5" ry="11"/>'
            f'<ellipse cx="{m * 49}" cy="113" rx="4" ry="6.5" transform="rotate({m * 24} {m * 49} 113)"/></g>'
            f'<path d="M{m * 26},62 Q{m * 54},66 {m * 67},102 Q{m * 60},111 {m * 47},109 '
            f'Q{m * 40},96 {m * 33},88Z" fill="url(#xg-pyjama)" stroke="{P}" stroke-width="2" stroke-linejoin="round"/>'
            f'<path d="M{m * 66},99 Q{m * 58},107 {m * 47},105" stroke="#FFF1E4" stroke-width="4" fill="none" stroke-linecap="round"/>'
        )

    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="4" fill="#FFF4D2"/>'
        for x, y in [
            (-20, 84),
            (17, 92),
            (-7, 106),
            (-28, 116),
            (26, 118),
            (-52, 86),
            (52, 84),
        ]
    )
    out.append('<g transform="translate(0,-66) scale(0.42)">')
    out.extend(
        [
            bun(-1),
            bun(1),
            f'<ellipse cy="-2" rx="65" ry="62" fill="url(#xg-hairgirl)" stroke="{H}" stroke-width="1.8"/>',
            leg(-1),
            leg(1),
            f'<path d="M-22,56 Q-40,64 -43,128 Q0,140 43,128 Q40,64 22,56Z" fill="url(#xg-pyjama)" stroke="{P}" stroke-width="2"/>',
            arm(-1),
            arm(1),
            dots,
            f'<path d="M0,70 V131" stroke="{P}" stroke-width="1.6" opacity="0.6"/>',
            (
                f'<g fill="#FFF8EC" stroke="{P}" stroke-width="1.2">'
                '<circle cx="4" cy="84" r="2.6"/><circle cx="4" cy="101" r="2.6"/><circle cx="4" cy="118" r="2.6"/></g>'
            ),
            f'<path d="M-26,58 Q-22,76 -5,74 L0,66 L5,74 Q22,76 26,58Z" fill="#FFF1E4" stroke="{P}" stroke-width="1.8" stroke-linejoin="round"/>',
            (
                f'<g fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8">'
                '<circle cx="-57" cy="16" r="9"/><circle cx="57" cy="16" r="9"/></g>'
            ),
            (
                f'<path d="M-56,4 Q-56,-46 0,-46 Q56,-46 56,4 Q57,34 34,50 Q18,60 0,60 '
                f'Q-18,60 -34,50 Q-57,34 -56,4Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8"/>'
            ),
            (
                f'<path d="M-61,8 Q-68,-60 0,-63 Q68,-60 61,8 Q53,-2 49,-19 Q42,-13 33,-12 '
                f"Q34,-18 32,-24 Q20,-12 4,-12 Q7,-18 6,-24 Q-8,-11 -26,-11 Q-23,-17 -24,-23 "
                f'Q-34,-15 -48,-16 Q-52,-3 -61,8Z" fill="url(#xg-hairgirl)" stroke="{H}" stroke-width="1.8" stroke-linejoin="round"/>'
            ),
            (
                f'<path d="M0,-61 Q-3,-44 6,-26 M-10,-59 Q-22,-44 -23,-26 M12,-60 Q28,-46 32,-27 '
                f'M-24,-54 Q-42,-40 -48,-20 M26,-54 Q44,-40 49,-22" stroke="{H}" stroke-width="1.6" fill="none" stroke-linecap="round" opacity="0.45"/>'
            ),
            '<path d="M-38,-41 Q-24,-51 -8,-51 M12,-51 Q24,-49 33,-43" stroke="#B48A74" stroke-width="3.6" fill="none" stroke-linecap="round" opacity="0.7"/>',
            tie(-1),
            tie(1),
            '<path d="M-30,-6 Q-24,-11 -17,-9 M30,-6 Q24,-11 17,-9" stroke="#7A5442" stroke-width="2.4" fill="none" stroke-linecap="round" opacity="0.7"/>',
            _person_eyes_fine(23, 11, 1.0, H),
            '<circle cx="-37" cy="28" r="13" fill="url(#xg-blush)"/><circle cx="37" cy="28" r="13" fill="url(#xg-blush)"/>',
            '<path d="M-3,22 Q0,25 3,22" stroke="#D98F72" stroke-width="2.2" fill="none" stroke-linecap="round"/>',
            '<path d="M-9,29 Q0,33 9,29 Q7,40 0,40 Q-7,40 -9,29Z" fill="#C9605A" stroke="#A94D48" stroke-width="1.6" stroke-linejoin="round"/>',
            '<path d="M-4.5,37.5 Q0,34 4.5,37.5 Q0,41 -4.5,37.5Z" fill="#F29C93"/>',
        ]
    )
    out.append("</g>")


def _mum(out: list[str]) -> None:
    """Finalized Mum ported verbatim from little/fine.js mumFine(false) — unified coordinates, zero gap."""
    H, T = "#4A3026", "#6E9C8B"

    def arm(m: int) -> str:
        return (
            f'<path d="M{m * 40},84 Q{m * 70},88 {m * 76},128 Q{m * 78},150 {m * 40},158 '
            f'L{m * 24},156 Q{m * 20},146 {m * 26},142 Q{m * 46},140 {m * 48},128Z" '
            f'fill="url(#xg-mumtop)" stroke="{T}" stroke-width="2" stroke-linejoin="round"/>'
        )

    def lock(m: int) -> str:
        return (
            f'<path d="M{m * 47},-14 Q{m * 70},24 {m * 62},62 Q{m * 60},88 {m * 58},106 '
            f"Q{m * 54},118 {m * 42},122 Q{m * 47},110 {m * 40},96 Q{m * 34},78 {m * 42},52 "
            f'Q{m * 50},22 {m * 47},-14Z" fill="url(#xg-hairmum)" stroke="{H}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<path d="M{m * 56},16 Q{m * 60},44 {m * 51},68 Q{m * 47},84 {m * 54},100 '
            f'M{m * 50},30 Q{m * 52},50 {m * 44},70 Q{m * 40},84 {m * 45},96" stroke="{H}" '
            'stroke-width="1.6" fill="none" stroke-linecap="round" opacity="0.45"/>'
            f'<path d="M{m * 60},34 Q{m * 61},50 {m * 57},64" stroke="#C09A82" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.6"/>'
        )

    out.append('<g transform="translate(0,-72) scale(0.405)">')
    out.extend(
        [
            f'<path d="M-60,-6 Q-64,-70 0,-72 Q64,-70 60,-6 Q66,50 52,92 H-52 Q-66,50 -60,-6Z" fill="url(#xg-hairmum)" stroke="{H}" stroke-width="1.8"/>',
            (
                '<g stroke="#5F7194" stroke-width="2" stroke-linejoin="round">'
                '<path d="M46,136 Q92,136 95,158 Q95,176 70,177 L-24,177 Q-34,170 -22,163 L30,156Z" fill="#7185A8"/>'
                f'<g fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8">'
                '<ellipse cx="-34" cy="172" rx="14" ry="7"/><ellipse cx="38" cy="173" rx="14" ry="7"/></g>'
                '<path d="M-46,136 Q-92,136 -95,158 Q-95,176 -70,177 L22,178 Q34,171 22,163 L-30,156Z" fill="#7C8FB0"/></g>'
            ),
            '<path d="M-78,152 Q-62,146 -48,152 M-60,168 Q-30,164 2,170 M78,152 Q64,147 52,152" stroke="#5F7194" stroke-width="1.6" fill="none" stroke-linecap="round" opacity="0.55"/>',
            f'<path d="M-20,74 Q-46,78 -54,92 Q-48,120 -52,150 Q0,162 52,150 Q48,120 54,92 Q46,78 20,74Z" fill="url(#xg-mumtop)" stroke="{T}" stroke-width="2"/>',
            '<path d="M-14,50 V74 Q-14,90 0,91 Q14,90 14,74 V50Z" fill="#F9D3BA"/>',
            '<path d="M-14,60 Q0,72 14,60 V54 H-14Z" fill="#E5A98A" opacity="0.45"/>',
            '<path d="M-20,74 Q-17,94 0,95 Q17,94 20,74" stroke="#E4F1EA" stroke-width="5" fill="none" stroke-linecap="round"/>',
            arm(-1),
            arm(1),
            (
                f'<g fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8">'
                '<path d="M27,142 Q10,140 0,147 Q-4,154 4,158 Q18,160 28,156Z"/>'
                '<path d="M-27,142 Q-8,138 8,144 Q15,147 13,151 Q12,156 4,157 Q-14,161 -28,156Z"/>'
                '<path d="M12,148.5 Q4,148 -3,147 M10,153.5 Q3,153 -3,152" fill="none" stroke-width="1.4" stroke-linecap="round"/></g>'
            ),
            f'<path d="M-51,0 Q-50,-54 0,-54 Q50,-54 51,0 Q50,30 27,53 Q13,65 0,65 Q-13,65 -27,53 Q-50,30 -51,0Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.8"/>',
            lock(-1),
            lock(1),
            f'<path d="M-57,14 Q-68,-68 2,-71 Q68,-68 57,14 Q53,-14 38,-28 Q24,-38 14,-52 Q0,-24 -30,-16 Q-50,-10 -57,14Z" fill="url(#xg-hairmum)" stroke="{H}" stroke-width="1.8" stroke-linejoin="round"/>',
            f'<path d="M14,-55 Q2,-32 -28,-22 M9,-61 Q-10,-40 -42,-24 M-2,-66 Q-32,-54 -52,-20 M20,-58 Q30,-42 46,-28 M26,-62 Q46,-48 54,-18" stroke="{H}" stroke-width="1.6" fill="none" stroke-linecap="round" opacity="0.45"/>',
            '<path d="M-42,-42 Q-28,-55 -10,-58 M32,-54 Q42,-47 47,-38" stroke="#C09A82" stroke-width="3.6" fill="none" stroke-linecap="round" opacity="0.7"/>',
            '<path d="M-29,-9 Q-22,-14 -13,-11 M29,-9 Q22,-14 13,-11" stroke="#7A5442" stroke-width="2.4" fill="none" stroke-linecap="round" opacity="0.75"/>',
            _person_eyes_fine(21, 7, 0.88, H),
            '<circle cx="-33" cy="25" r="12" fill="url(#xg-blush)"/><circle cx="33" cy="25" r="12" fill="url(#xg-blush)"/>',
            '<path d="M-3.5,20 Q0,23.5 3.5,20" stroke="#D98F72" stroke-width="2.2" fill="none" stroke-linecap="round"/>',
            '<path d="M-12,34 Q0,45 12,34" stroke="#B4544C" stroke-width="3.2" fill="none" stroke-linecap="round"/>',
        ]
    )
    out.append("</g>")


def _dad(out: list[str]) -> None:
    """Warm storybook Dad: soft sloped-shoulder cardigan, collared shirt, oval face, thin glasses."""
    H = "#3B2D2A"
    out.extend(
        [
            # Soft shoes & trousers peeking at bottom
            '<ellipse cx="-9.5" cy="-1.5" rx="7" ry="4" fill="#8D7A68" stroke="#6E5D4E" stroke-width="1.1"/>',
            '<ellipse cx="9.5" cy="-1.5" rx="7" ry="4" fill="#8D7A68" stroke="#6E5D4E" stroke-width="1.1"/>',
            '<path d="M-16,-14 L-15,-3 Q-9.5,-1 -4,-3 L-3,-14Z M3,-14 L4,-3 Q9.5,-1 15,-3 L16,-14Z" fill="#7D8FA8" stroke="#5A6C86" stroke-width="1.1"/>',
            # Soft sloped-shoulder sweater torso
            '<path d="M-11,-50 Q-23,-48 -26,-36 Q-28,-22 -24,-10 Q0,-6 24,-10 Q28,-22 26,-36 Q23,-48 11,-50Z" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.3" stroke-linejoin="round"/>',
            # Shirt collar & cardigan V-line + buttons
            '<path d="M-9,-50 L0,-37 L9,-50Z" fill="url(#fx-white)" stroke="#8AA4C8" stroke-width="1.05" stroke-linejoin="round"/>',
            '<path d="M0,-37 V-10" stroke="#5E7FB3" stroke-width="1.1" opacity="0.6"/>',
            '<circle cx="3" cy="-29" r="1.4" fill="#FFF8EC" stroke="#5E7FB3" stroke-width="0.7"/>',
            '<circle cx="3" cy="-20" r="1.4" fill="#FFF8EC" stroke="#5E7FB3" stroke-width="0.7"/>',
            # Curved soft sleeves + hands
            '<path d="M-21,-45 Q-32,-38 -31,-20 Q-30,-14 -24,-14 Q-21,-22 -20,-32Z" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.25" stroke-linejoin="round"/>',
            '<path d="M21,-45 Q32,-38 31,-20 Q30,-14 24,-14 Q21,-22 20,-32Z" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.25" stroke-linejoin="round"/>',
            f'<circle cx="-27" cy="-12" r="4.2" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.1"/>',
            f'<circle cx="27" cy="-12" r="4.2" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.1"/>',
            # Back hair + soft oval head + tucked neck
            f'<path d="M-20,-74 Q-21,-96 0,-97 Q21,-96 20,-74 Q20,-64 16,-60 H-16 Q-20,-64 -20,-74Z" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            *_soft_head(-72, 18.8, 20.5, neck_top=-55, neck_bot=-47),
            *_soft_bangs(
                -72, 18.8, 20.5, "url(#fx-hairBlack)", H, "#7D6A68", part="short"
            ),
            *_story_face(
                -70,
                7.6,
                eye_rx=2.8,
                eye_ry=3.4,
                lid=H,
                brow=H,
                mouth="#B4544C",
                blush_r=4.0,
            ),
            # Delicate thin round glasses framed around (not crossing) the eyes
            (
                '<g fill="#FFFFFF" fill-opacity="0.16" stroke="#6E584B" stroke-width="1.25">'
                '<circle cx="-7.6" cy="-70" r="5.9"/><circle cx="7.6" cy="-70" r="5.9"/>'
                '<path d="M-1.7,-70 Q0,-71.5 1.7,-70" fill="none"/></g>'
            ),
        ]
    )


def _mom_dad(out: list[str]) -> None:
    """Warm Mom & Dad standing close together — soft ovals, layered hair, sloped shoulders."""
    HM, HD = "#4A3026", "#3B2D2A"
    out.extend(
        [
            # Left: Mini Mum (shifted x = -19)
            '<g transform="translate(-19,0)">',
            f'<path d="M-16,-68 Q-18,-89 0,-90 Q18,-89 16,-68 Q19,-46 14,-34 H-14 Q-19,-46 -16,-68Z" fill="url(#xg-hairmum)" stroke="{HM}" stroke-width="1.2"/>',
            '<path d="M-8,-44 Q-17,-42 -20,-28 Q-21,-14 -19,-2 Q0,2 19,-2 Q21,-14 20,-28 Q17,-42 8,-44Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.25"/>',
            '<path d="M-7,-44 Q0,-38 7,-44" fill="none" stroke="#FFF4F0" stroke-width="2.2" stroke-linecap="round"/>',
            '<path d="M-16,-38 Q-23,-30 -21,-16 Q-18,-13 -15,-16" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.15"/>',
            '<path d="M16,-38 Q22,-30 20,-16 Q17,-13 14,-16" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.15"/>',
            *_soft_head(-66, 14.5, 16.0, neck_top=-53, neck_bot=-42),
            *_soft_bangs(
                -66, 14.5, 16.0, "url(#xg-hairmum)", HM, "#C09A82", part="side"
            ),
            *_story_face(
                -64.5,
                5.6,
                eye_rx=2.3,
                eye_ry=2.9,
                lid=HM,
                brow="#7A5442",
                blush_r=3.3,
                brows=False,
            ),
            "</g>",
            # Right: Mini Dad (shifted x = +19)
            '<g transform="translate(19,0)">',
            '<path d="M-9,-47 Q-18,-45 -21,-30 Q-22,-15 -20,-2 Q0,2 20,-2 Q22,-15 21,-30 Q18,-45 9,-47Z" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.25"/>',
            '<path d="M-7,-47 L0,-37 L7,-47Z" fill="url(#fx-white)" stroke="#8AA4C8" stroke-width="0.9"/>',
            '<path d="M-17,-41 Q-23,-32 -21,-16 Q-18,-13 -15,-16" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.15"/>',
            '<path d="M17,-41 Q24,-32 22,-16 Q19,-13 16,-16" fill="url(#fx-blue)" stroke="#5E7FB3" stroke-width="1.15"/>',
            f'<path d="M-15.5,-71 Q-16,-91 0,-92 Q16,-91 15.5,-71 Q15,-63 12,-60 H-12 Q-15,-63 -15.5,-71Z" fill="url(#fx-hairBlack)" stroke="{HD}" stroke-width="1.15"/>',
            *_soft_head(-69, 14.8, 16.2, neck_top=-56, neck_bot=-45),
            *_soft_bangs(
                -69, 14.8, 16.2, "url(#fx-hairBlack)", HD, "#7D6A68", part="short"
            ),
            *_story_face(
                -67.5,
                5.8,
                eye_rx=2.3,
                eye_ry=2.8,
                lid=HD,
                brow=HD,
                blush_r=3.3,
                brows=False,
            ),
            '<g fill="none" stroke="#6E584B" stroke-width="1.05"><circle cx="-5.8" cy="-67.5" r="4.4"/><circle cx="5.8" cy="-67.5" r="4.4"/><path d="M-1.4,-67.5 H1.4"/></g>',
            "</g>",
            # Floating warm heart between them
            '<path d="M0,-88 C-2,-95 -10,-94 -10,-87 C-10,-81 0,-75 0,-75 C0,-75 10,-81 10,-87 C10,-94 2,-95 0,-88Z" fill="url(#fx-rose)" stroke="#C96F82" stroke-width="1.1"/>',
        ]
    )


def _snow_princess(out: list[str]) -> None:
    """Graceful Snow Princess: braided golden hair, flowing ice-blue gown, snowflake wand."""
    G = "#B88930"
    out.extend(
        [
            # Soft translucent cloak flowing behind
            '<path d="M-18,-48 Q-39,-26 -37,-1 Q0,8 37,-1 Q39,-26 18,-48Z" fill="url(#fx-cloakBlue)" opacity="0.68" stroke="#7F9ED8" stroke-width="1.15"/>',
            # Side-swept golden braid over left shoulder
            '<path d="M-15,-64 Q-26,-48 -24,-30 Q-22,-18 -18,-10" fill="none" stroke="url(#fx-hairGold)" stroke-width="7.5" stroke-linecap="round"/>',
            f'<path d="M-21,-52 Q-25,-48 -22,-44 M-23,-40 Q-26,-36 -22,-32 M-21,-28 Q-24,-24 -20,-20" fill="none" stroke="{G}" stroke-width="1.1" opacity="0.65" stroke-linecap="round"/>',
            # Fitted ice-blue gown with waist curve & sheer skirt sheen
            '<path d="M-11,-50 Q-18,-48 -17,-34 Q-26,-16 -30,-2 Q0,6 30,-2 Q26,-16 17,-34 Q18,-48 11,-50Z" fill="url(#fx-iceCloth)" stroke="#7FA9D8" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-10,-48 Q0,-44 10,-48 L15,-6 Q0,-1 -15,-6Z" fill="url(#fx-white)" opacity="0.65"/>',
            '<path d="M-15,-33 Q0,-29 15,-33" fill="none" stroke="#9FC2E8" stroke-width="1.6" stroke-linecap="round"/>',
            '<path d="M-25,-8 Q0,-1 25,-8" fill="none" stroke="#B7D4EE" stroke-width="1.4" stroke-dasharray="3,3"/>',
            # Soft sleeves & hands (right hand raising snowflake crystal)
            '<path d="M-15,-45 Q-26,-38 -25,-22 Q-21,-20 -18,-24 Q-18,-33 -14,-37Z" fill="url(#fx-iceCloth)" stroke="#7FA9D8" stroke-width="1.15"/>',
            f'<circle cx="-22" cy="-21" r="3.6" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            '<path d="M15,-45 Q27,-42 32,-48 Q33,-43 29,-39 Q22,-36 15,-37Z" fill="url(#fx-iceCloth)" stroke="#7FA9D8" stroke-width="1.15"/>',
            f'<circle cx="32.5" cy="-46.5" r="3.7" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            # Back golden hair + oval head + neck + bangs
            f'<path d="M-20,-70 Q-22,-95 0,-96 Q22,-95 20,-70 Q19,-56 14,-52 H-14 Q-19,-56 -20,-70Z" fill="url(#fx-hairGold)" stroke="{G}" stroke-width="1.2"/>',
            *_soft_head(-70, 18.8, 20.0, neck_top=-54, neck_bot=-47),
            *_soft_bangs(
                -70, 18.8, 20.0, "url(#fx-hairGold)", G, "#FFF5C8", part="side"
            ),
            # Delicate ice crown
            f'<polygon points="-10,-89 -12,-101 -4,-94 0,-105 4,-94 12,-101 10,-89" fill="url(#fx-gold)" stroke="{G}" stroke-width="1.1" stroke-linejoin="round"/>',
            '<circle cx="0" cy="-94" r="2.2" fill="url(#fx-ice)" stroke="#7FA9D8" stroke-width="0.7"/>',
            *_story_face(
                -68,
                7.2,
                eye_rx=3.0,
                eye_ry=3.8,
                lid="#5A6B9A",
                brow="#A88240",
                mouth="#B85C72",
            ),
            # Snowflake wand crystal
            '<circle cx="38" cy="-54" r="11.5" fill="url(#fx-ice)" fill-opacity="0.78" stroke="#7FA9D8" stroke-width="1.25"/>',
            '<path d="M38,-61 V-47 M31,-54 H45 M33,-59 L43,-49 M33,-49 L43,-59" stroke="#5E93C4" stroke-width="1.3" stroke-linecap="round"/>',
        ]
    )


def _nezha(out: list[str]) -> None:
    """Spirited little Nezha: flowing red silk ribbon, lotus vest, wind-fire wheels, twin buns."""
    H = "#2E2226"
    out.extend(
        [
            # Flowing red silk ribbon arching behind shoulders
            '<path d="M-42,-44 Q-22,-84 0,-56 Q22,-28 43,-60" fill="none" stroke="url(#fx-red)" stroke-width="5.2" stroke-linecap="round" opacity="0.86"/>',
            '<path d="M-42,-44 Q-22,-84 0,-56 Q22,-28 43,-60" fill="none" stroke="#FFE2D6" stroke-width="1.2" stroke-linecap="round" opacity="0.55"/>',
            # Wind-fire wheels with stylized flame wisps
            (
                '<g><ellipse cx="-14" cy="-3.5" rx="12" ry="9.5" fill="url(#fx-gold)" stroke="#D06A3E" stroke-width="1.4"/>'
                '<circle cx="-14" cy="-3.5" r="4.2" fill="url(#fx-orange)"/>'
                '<path d="M-26,-4 Q-32,-9 -27,-13 M-24,2 Q-30,1 -28,-3" stroke="#E87246" stroke-width="1.5" fill="none" stroke-linecap="round"/>'
                '<ellipse cx="14" cy="-3.5" rx="12" ry="9.5" fill="url(#fx-gold)" stroke="#D06A3E" stroke-width="1.4"/>'
                '<circle cx="14" cy="-3.5" r="4.2" fill="url(#fx-orange)"/>'
                '<path d="M26,-4 Q32,-9 27,-13 M24,2 Q30,1 28,-3" stroke="#E87246" stroke-width="1.5" fill="none" stroke-linecap="round"/></g>'
            ),
            # Soft pleated tunic & lotus-petal apron
            '<path d="M-11,-48 Q-18,-45 -20,-30 L-23,-11 Q0,-7 23,-11 L20,-30 Q18,-45 11,-48Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-13,-44 Q0,-41 13,-44 Q11,-27 0,-18 Q-11,-27 -13,-44Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1.15" stroke-linejoin="round"/>',
            '<path d="M-15,-14 Q-9,-21 -3,-14 Q3,-21 9,-14 Q15,-21 20,-14" fill="none" stroke="#F0A5B8" stroke-width="1.4" stroke-linecap="round"/>',
            # Soft curved arms & little hands
            '<path d="M-17,-42 Q-29,-45 -33,-52 Q-29,-55 -25,-51 Q-21,-47 -16,-45Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.1"/>',
            f'<circle cx="-33" cy="-52" r="3.8" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.05"/>',
            '<path d="M17,-42 Q29,-45 33,-52 Q29,-55 25,-51 Q21,-47 16,-45Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.1"/>',
            f'<circle cx="33" cy="-52" r="3.8" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.05"/>',
            # Universe ring held in right hand
            '<circle cx="37" cy="-56" r="8" fill="none" stroke="url(#fx-gold)" stroke-width="3"/>',
            '<circle cx="37" cy="-56" r="8" fill="none" stroke="#C88B2E" stroke-width="0.9"/>',
            # Twin buns + red ribbon ties
            f'<circle cx="-18" cy="-86" r="8.5" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            f'<circle cx="18" cy="-86" r="8.5" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            '<path d="M-25,-83 Q-18,-80 -11,-83 M11,-83 Q18,-80 25,-83" stroke="#E05C52" stroke-width="2.6" fill="none" stroke-linecap="round"/>',
            # Soft child oval head + neck + layered bangs + cinnabar dot
            *_soft_head(-68, 19.2, 19.5, neck_top=-52, neck_bot=-46),
            *_soft_bangs(-68, 19.2, 19.5, "url(#fx-hairBlack)", H, "#7D6A68"),
            '<path d="M0,-76 L2.2,-73 L0,-70 L-2.2,-73Z" fill="url(#fx-red)"/>',
            *_story_face(
                -65.5, 7.2, eye_rx=3.1, eye_ry=3.8, lid=H, brow=H, open_smile=True
            ),
        ]
    )


def _wukong(out: list[str]) -> None:
    """Playful Little Wukong: fluffy somersault cloud, tiger-skin kilt, peach-heart monkey face, staff."""
    M = "#B57830"
    out.extend(
        [
            # Fluffy multi-puff somersault cloud
            '<path d="M-34,-2 Q-38,-14 -24,-15 Q-18,-24 -4,-20 Q8,-26 20,-17 Q36,-16 34,-2 Q20,6 0,5 Q-20,6 -34,-2Z" fill="url(#fx-cloud)" stroke="#A3C0E2" stroke-width="1.3"/>',
            # Curled monkey tail peeking on left
            '<path d="M-16,-18 Q-36,-22 -34,-38 Q-32,-46 -26,-42" fill="none" stroke="#DF9844" stroke-width="4" stroke-linecap="round"/>',
            # Golden tunic + wavy tiger-skin skirt
            '<path d="M-11,-48 Q-19,-45 -20,-30 L-19,-14 Q0,-10 19,-14 L20,-30 Q19,-45 11,-48Z" fill="url(#fx-goldCloth)" stroke="#C69436" stroke-width="1.3"/>',
            '<path d="M-20,-26 Q0,-23 20,-26 L21,-13 Q10,-9 0,-12 Q-10,-9 -21,-13Z" fill="url(#fx-orange)" stroke="#B87634" stroke-width="1.15"/>',
            '<path d="M-12,-24 Q-10,-18 -13,-14 M0,-24 Q2,-18 -1,-13 M12,-24 Q10,-18 13,-14" stroke="#8C4E22" stroke-width="1.6" fill="none" stroke-linecap="round"/>',
            # Curved arms + monkey hands
            '<path d="M-18,-42 Q-28,-35 -26,-23 Q-22,-21 -19,-25 Q-19,-32 -16,-36Z" fill="url(#fx-goldCloth)" stroke="#C69436" stroke-width="1.15"/>',
            f'<circle cx="-24" cy="-22" r="3.8" fill="url(#fx-cream)" stroke="{M}" stroke-width="1"/>',
            '<path d="M18,-42 Q26,-44 30,-50 Q31,-45 27,-40 Q22,-36 17,-36Z" fill="url(#fx-goldCloth)" stroke="#C69436" stroke-width="1.15"/>',
            f'<circle cx="29.5" cy="-49" r="3.9" fill="url(#fx-cream)" stroke="{M}" stroke-width="1"/>',
            # Monkey ears + soft wide oval monkey head
            f'<ellipse cx="-21.5" cy="-68" rx="5.5" ry="6.5" fill="url(#fx-orange)" stroke="{M}" stroke-width="1.15"/>',
            f'<ellipse cx="21.5" cy="-68" rx="5.5" ry="6.5" fill="url(#fx-orange)" stroke="{M}" stroke-width="1.15"/>',
            '<ellipse cx="-21.5" cy="-68" rx="2.8" ry="3.6" fill="#F6C8A0"/><ellipse cx="21.5" cy="-68" rx="2.8" ry="3.6" fill="#F6C8A0"/>',
            f'<ellipse cx="0" cy="-68" rx="20.5" ry="18.8" fill="url(#fx-orange)" stroke="{M}" stroke-width="1.3"/>',
            # Classic peach-heart cream face mask
            '<path d="M-16.5,-67 Q-14,-79 -4,-76 Q0,-72 0,-70 Q0,-72 4,-76 Q14,-79 16.5,-67 Q17,-51 0,-50 Q-17,-51 -16.5,-67Z" fill="url(#fx-cream)" stroke="#DFBA92" stroke-width="1"/>',
            # Golden headband
            '<path d="M-18,-80 Q0,-87 18,-80" fill="none" stroke="url(#fx-gold)" stroke-width="4.2" stroke-linecap="round"/>',
            '<path d="M-18,-80 Q0,-87 18,-80" fill="none" stroke="#C88B2E" stroke-width="0.9" stroke-linecap="round"/>',
            '<circle cx="0" cy="-84" r="2.8" fill="url(#fx-red)"/>',
            *_story_face(
                -65.5,
                6.8,
                eye_rx=3.0,
                eye_ry=3.6,
                lid="#6A4222",
                brow="#8A5A32",
                mouth="#8A5A32",
                open_smile=True,
            ),
            # Golden cudgel staff
            '<line x1="25" y1="-90" x2="36" y2="-10" stroke="url(#fx-red)" stroke-width="4.6" stroke-linecap="round"/>',
            '<line x1="25" y1="-90" x2="26.8" y2="-76" stroke="url(#fx-gold)" stroke-width="5.2" stroke-linecap="round"/>',
            '<line x1="34.2" y1="-22" x2="36" y2="-10" stroke="url(#fx-gold)" stroke-width="5.2" stroke-linecap="round"/>',
        ]
    )


def _nuwa(out: list[str]) -> None:
    """Gentle Nuwa: flowing Hanfu wide sleeves, jade ribbon, five-color sky stones."""
    H = "#2E2226"
    out.extend(
        [
            '<path d="M-40,-44 Q0,-80 40,-44" fill="none" stroke="url(#fx-teal)" stroke-width="4.8" stroke-linecap="round" opacity="0.82"/>',
            # Long dark back hair
            f'<path d="M-19,-68 Q-22,-94 0,-95 Q22,-94 19,-68 Q23,-44 17,-26 H-17 Q-23,-44 -19,-68Z" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            # Flowing Hanfu dress with cross-collar and sash
            '<path d="M-11,-49 Q-19,-46 -22,-30 L-30,-2 Q0,5 30,-2 L22,-30 Q19,-46 11,-49Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-11,-49 L2,-34 L11,-49" fill="none" stroke="#FFF6F0" stroke-width="2.4" stroke-linecap="round"/>',
            '<path d="M-11,-44 L11,-44 L15,-2 L-15,-2Z" fill="url(#fx-white)" opacity="0.58"/>',
            '<path d="M-17,-31 Q0,-27 17,-31" fill="none" stroke="url(#fx-teal)" stroke-width="3.2" stroke-linecap="round"/>',
            # Wide flowing sleeves + hands
            '<path d="M-17,-44 Q-29,-38 -31,-20 Q-23,-17 -18,-23Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.15"/>',
            '<path d="M17,-44 Q29,-38 30,-24 Q24,-20 18,-25Z" fill="url(#fx-roseCloth)" stroke="#C0708C" stroke-width="1.15"/>',
            # High bun + golden hairpin
            f'<circle cx="0" cy="-93" r="8.5" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            '<path d="M-12,-93 H12" stroke="url(#fx-gold)" stroke-width="2.2" stroke-linecap="round"/>',
            '<circle cx="0" cy="-90" r="2.8" fill="url(#fx-gold)"/>',
            *_soft_head(-68, 18.6, 19.8, neck_top=-52, neck_bot=-46),
            *_soft_bangs(-68, 18.6, 19.8, "url(#fx-hairBlack)", H, "#7D6A68"),
            *_story_face(-66, 7.0, eye_rx=3.0, eye_ry=3.7, lid=H, brow=H),
            # Floating five-color sky-mending gems
            '<circle cx="32" cy="-58" r="5.6" fill="url(#fx-red)" stroke="#B76A5E" stroke-width="1"/>',
            '<circle cx="42" cy="-46" r="5.6" fill="url(#fx-gold)" stroke="#C99B3C" stroke-width="1"/>',
            '<circle cx="33" cy="-34" r="5.6" fill="url(#fx-green)" stroke="#6E9E6A" stroke-width="1"/>',
            '<circle cx="43" cy="-23" r="5.2" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1"/>',
            '<circle cx="34" cy="-13" r="5.2" fill="url(#fx-purple)" stroke="#8D7BC0" stroke-width="1"/>',
        ]
    )


def _mulan(out: list[str]) -> None:
    """Brave Hua Mulan: flowing red cloak, fitted tunic armor, high ponytail, gentle confident smile."""
    H = "#2E2226"
    out.extend(
        [
            # Wind-swept red cloak
            '<path d="M-16,-48 Q-37,-30 -32,-2 Q0,6 32,-2 Q37,-30 16,-48Z" fill="url(#fx-cloakRed)" stroke="#B8554E" stroke-width="1.3" stroke-linejoin="round"/>',
            # Soft boots
            '<ellipse cx="-8" cy="-1.5" rx="6" ry="3.6" fill="#6E5042" stroke="#4D362B" stroke-width="1"/>',
            '<ellipse cx="8" cy="-1.5" rx="6" ry="3.6" fill="#6E5042" stroke="#4D362B" stroke-width="1"/>',
            # Fitted armor tunic + waist sash
            '<path d="M-11,-48 Q-18,-45 -18,-28 L-20,-6 Q0,-2 20,-6 L18,-28 Q18,-45 11,-48Z" fill="url(#fx-armor)" stroke="#B58B5A" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-18,-26 Q0,-23 18,-26" stroke="#C8554E" stroke-width="4.2" fill="none" stroke-linecap="round"/>',
            '<path d="M-10,-46 L0,-36 L10,-46" fill="none" stroke="#C8554E" stroke-width="1.6" stroke-linecap="round"/>',
            # Curved arms + hands
            '<path d="M-17,-43 Q-27,-36 -25,-20 Q-21,-18 -18,-22 Q-18,-31 -15,-35Z" fill="url(#fx-armor)" stroke="#B58B5A" stroke-width="1.15"/>',
            f'<circle cx="-22.5" cy="-19" r="3.6" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            '<path d="M17,-43 Q27,-36 25,-20 Q21,-18 18,-22 Q18,-31 15,-35Z" fill="url(#fx-armor)" stroke="#B58B5A" stroke-width="1.15"/>',
            f'<circle cx="22.5" cy="-19" r="3.6" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            # High dynamic ponytail with red tie
            f'<path d="M6,-88 Q26,-96 32,-68 Q28,-60 22,-66 Q20,-80 6,-82Z" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            '<circle cx="8" cy="-86" r="3.4" fill="url(#fx-red)"/>',
            *_soft_head(-68, 18.6, 19.6, neck_top=-52, neck_bot=-46),
            *_soft_bangs(
                -68, 18.6, 19.6, "url(#fx-hairBlack)", H, "#7D6A68", part="side"
            ),
            *_story_face(-66, 7.0, eye_rx=3.0, eye_ry=3.6, lid=H, brow=H),
        ]
    )


def _change(out: list[str]) -> None:
    """Graceful Chang'e in lavender silk gown with flowing ribbon and fluffy Jade Rabbit."""
    H = "#2E2226"
    out.extend(
        [
            '<path d="M-40,-54 Q0,-22 40,-54" fill="none" stroke="url(#fx-purple)" stroke-width="4.8" stroke-linecap="round" opacity="0.82"/>',
            f'<path d="M-19,-68 Q-22,-93 0,-94 Q22,-93 19,-68 Q22,-44 16,-28 H-16 Q-22,-44 -19,-68Z" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            '<path d="M-11,-49 Q-19,-46 -21,-30 L-31,-2 Q0,5 31,-2 L21,-30 Q19,-46 11,-49Z" fill="url(#fx-lavenderCloth)" stroke="#9A86CC" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-11,-44 L11,-44 L14,-2 L-14,-2Z" fill="url(#fx-white)" opacity="0.58"/>',
            '<path d="M-17,-32 Q0,-28 17,-32" fill="none" stroke="#B6A3E4" stroke-width="2.4" stroke-linecap="round"/>',
            '<path d="M-17,-44 Q-28,-36 -28,-20 Q-22,-18 -18,-23Z" fill="url(#fx-lavenderCloth)" stroke="#9A86CC" stroke-width="1.15"/>',
            '<path d="M17,-44 Q28,-36 28,-20 Q22,-18 18,-23Z" fill="url(#fx-lavenderCloth)" stroke="#9A86CC" stroke-width="1.15"/>',
            f'<circle cx="0" cy="-93" r="8.2" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.2"/>',
            '<circle cx="0" cy="-90" r="2.6" fill="url(#fx-gold)"/>',
            *_soft_head(-68, 18.6, 19.6, neck_top=-52, neck_bot=-46),
            *_soft_bangs(-68, 18.6, 19.6, "url(#fx-hairBlack)", H, "#7D6A68"),
            *_story_face(
                -66, 7.0, eye_rx=3.0, eye_ry=3.7, lid=H, brow=H, mouth="#8A64A8"
            ),
            # Fluffy Jade Rabbit beside her
            '<ellipse cx="34" cy="-12" rx="12" ry="10.5" fill="url(#xg-bunnyfur)" stroke="#B9A8C8" stroke-width="1.1"/>',
            '<ellipse cx="30" cy="-29" rx="3.4" ry="9.5" fill="url(#xg-bunnyfur)" stroke="#B9A8C8" stroke-width="1"/>',
            '<ellipse cx="38" cy="-29" rx="3.4" ry="9.5" fill="url(#xg-bunnyfur)" stroke="#B9A8C8" stroke-width="1"/>',
            '<ellipse cx="30" cy="-29" rx="1.5" ry="5.8" fill="#FBCFE8"/><ellipse cx="38" cy="-29" rx="1.5" ry="5.8" fill="#FBCFE8"/>',
            '<circle cx="31" cy="-14" r="1.5" fill="#5A3C30"/><circle cx="37" cy="-14" r="1.5" fill="#5A3C30"/>',
            '<circle cx="34" cy="-11.5" r="1.2" fill="#EC8F88"/>',
        ]
    )


def _rabbit(out: list[str]) -> None:
    """Finalized soft Bunny ported from little/fine.js bunnyFine()."""
    D, L = "#C9A98D", "#FFFFFF"

    def ear(m: int) -> str:
        return (
            f'<g transform="scale({m},1)">'
            f'<path d="M-34,-48 Q-46,-118 -26,-148 Q-6,-120 -12,-50Z" fill="url(#xg-bunnyfur)" stroke="{D}" stroke-width="2.2" stroke-linejoin="round"/>'
            '<path d="M-28,-58 Q-36,-112 -25,-136 Q-12,-112 -17,-56Z" fill="#F3B8B0"/></g>'
        )

    def eye(x: float) -> str:
        m = 1 if x >= 0 else -1
        return (
            f'<ellipse cx="{_f1(x)}" cy="-3" rx="9.5" ry="11" fill="url(#xg-iris)"/>'
            f'<circle cx="{_f1(x + 3)}" cy="-7.5" r="3.6" fill="#FFFFFF"/>'
            f'<circle cx="{_f1(x - 3)}" cy="1.5" r="1.7" fill="#FFFFFF" opacity="0.85"/>'
            f'<path d="M{_f1(x - m * 9.5)},-7.5 Q{_f1(x - m * 5)},-16 {_f1(x + m * 1.5)},-15.5 '
            f'Q{_f1(x + m * 9)},-14.5 {_f1(x + m * 11.5)},-6" stroke="#8A6A50" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
        )

    out.append('<g transform="translate(0,-58) scale(0.37)">')
    out.extend(
        [
            _furry_fine(0, 100, 50, 55, "xg-bunnyfur", D, L, "rbBody", 46),
            '<ellipse cy="108" rx="30" ry="36" fill="url(#xg-cream)"/>',
            _furry_fine(-46, 92, 13, 28, "xg-bunnyfur", D, L, "rbArmL", 14, 20),
            _furry_fine(46, 92, 13, 28, "xg-bunnyfur", D, L, "rbArmR", 14, -20),
            f'<ellipse cx="-32" cy="150" rx="24" ry="15" fill="url(#xg-cream)" stroke="{D}" stroke-width="1.8"/>',
            f'<ellipse cx="32" cy="150" rx="24" ry="15" fill="url(#xg-cream)" stroke="{D}" stroke-width="1.8"/>',
            ear(-1),
            ear(1),
            _furry_fine(0, 0, 62, 55, "xg-bunnyfur", D, L, "rbHead", 76),
            '<ellipse cx="-12" cy="20" rx="17" ry="13" fill="url(#xg-cream)"/>',
            '<ellipse cx="12" cy="20" rx="17" ry="13" fill="url(#xg-cream)"/>',
            eye(-24),
            eye(24),
            '<circle cx="-40" cy="14" r="15" fill="url(#xg-blush)"/>',
            '<circle cx="40" cy="14" r="15" fill="url(#xg-blush)"/>',
            '<path d="M-6,8 Q0,4 6,8 Q4,15 0,15 Q-4,15 -6,8Z" fill="#EC8F88"/>',
            '<path d="M0,15 v4 M-11,22 q5,7 11,0 q6,7 11,0" stroke="#9A6B4B" stroke-width="2.6" fill="none" stroke-linecap="round"/>',
        ]
    )
    out.append("</g>")


def _rabbit_detective(out: list[str]) -> None:
    """Detective Bunny: soft furry bunny head with capelet coat, curved arms and magnifying glass."""
    D = "#C9A98D"
    out.extend(
        [
            # Soft bunny shoes
            f'<ellipse cx="-9.5" cy="-1.5" rx="7.5" ry="4.2" fill="url(#xg-cream)" stroke="{D}" stroke-width="1.15"/>',
            f'<ellipse cx="9.5" cy="-1.5" rx="7.5" ry="4.2" fill="url(#xg-cream)" stroke="{D}" stroke-width="1.15"/>',
            # Soft A-line detective trench coat + capelet
            '<path d="M-12,-46 Q-20,-42 -22,-24 L-23,-5 Q0,-1 23,-5 L22,-24 Q20,-42 12,-46Z" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-18,-42 Q0,-33 18,-42 L22,-28 Q0,-22 -22,-28Z" fill="url(#fx-cloakBlue)" stroke="#5E8AC4" stroke-width="1.15" stroke-linejoin="round"/>',
            '<path d="M-20,-21 Q0,-18 20,-21" stroke="#5376A8" stroke-width="2.2" fill="none"/>',
            '<circle cx="0" cy="-20" r="3" fill="url(#fx-gold)" stroke="#B88830" stroke-width="0.8"/>',
            # Soft coat sleeves + paws
            '<path d="M-18,-38 Q-28,-30 -25,-18 Q-21,-17 -19,-21Z" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1.15"/>',
            f'<circle cx="-23" cy="-18" r="3.6" fill="url(#xg-bunnyfur)" stroke="{D}" stroke-width="1"/>',
            '<path d="M18,-38 Q27,-34 29,-24 Q25,-21 21,-24Z" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1.15"/>',
            f'<circle cx="26" cy="-24" r="3.6" fill="url(#xg-bunnyfur)" stroke="{D}" stroke-width="1"/>',
            # Soft long bunny ears (organic tapered path, not rigid ovals)
            f'<path d="M-12,-76 Q-18,-102 -10,-112 Q-2,-102 -4,-76Z" fill="url(#xg-bunnyfur)" stroke="{D}" stroke-width="1.25" stroke-linejoin="round"/>',
            '<path d="M-10,-80 Q-14,-99 -9.5,-106 Q-5,-99 -6.5,-80Z" fill="#F3B8B0"/>',
            f'<path d="M12,-76 Q18,-102 10,-112 Q2,-102 4,-76Z" fill="url(#xg-bunnyfur)" stroke="{D}" stroke-width="1.25" stroke-linejoin="round"/>',
            '<path d="M10,-80 Q14,-99 9.5,-106 Q5,-99 6.5,-80Z" fill="#F3B8B0"/>',
            # Wide soft bunny cheeks head (rx > ry like bunnyFine)
            _furry(0, -64, 21.5, 19.0, "xg-bunnyfur", D, "#FFFFFF", "detHead", 18),
            '<ellipse cx="-6.5" cy="-57" rx="7.2" ry="5.5" fill="url(#xg-cream)"/>',
            '<ellipse cx="6.5" cy="-57" rx="7.2" ry="5.5" fill="url(#xg-cream)"/>',
            *_eye(-8.0, -65, 3.2, 3.9, "#7A5A3E", 1.45),
            *_eye(8.0, -65, 3.2, 3.9, "#7A5A3E", 1.45),
            '<circle cx="-13.5" cy="-59" r="4.6" fill="url(#xg-blush)"/>',
            '<circle cx="13.5" cy="-59" r="4.6" fill="url(#xg-blush)"/>',
            '<path d="M-3.5,-59 Q0,-61.5 3.5,-59 Q2,-54.8 0,-54.8 Q-2,-54.8 -3.5,-59Z" fill="#EC8F88"/>',
            '<path d="M0,-54.8 v2.2 M-5.5,-51 q2.75,3.4 5.5,0 q2.75,3.4 5.5,0" stroke="#8A6A50" stroke-width="1.35" fill="none" stroke-linecap="round"/>',
            # Magnifying glass held in paw
            '<line x1="25" y1="-26" x2="18" y2="-18" stroke="#9A7048" stroke-width="3.2" stroke-linecap="round"/>',
            '<circle cx="33" cy="-35" r="9.8" fill="#FFF7E0" fill-opacity="0.72" stroke="#C99B3C" stroke-width="1.9"/>',
            '<path d="M29,-39 Q33,-42 36.5,-38" fill="none" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/>',
        ]
    )


def _little_dragon(out: list[str]) -> None:
    """Friendly Little Dragon: curved tail, scalloped wings, soft wide snout, feet & bubbles."""
    G = "#5A8E5C"
    out.extend(
        [
            # Curled dragon tail with cream spine ridges
            f'<path d="M-18,-14 Q-40,-10 -38,-28 Q-36,-36 -29,-32 Q-28,-22 -16,-20Z" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.25" stroke-linejoin="round"/>',
            # Soft scalloped little wings
            f'<path d="M-18,-36 Q-40,-56 -34,-26 Q-26,-23 -18,-28Z" fill="url(#fx-green)" stroke="{G}" stroke-width="1.2" stroke-linejoin="round"/>',
            f'<path d="M18,-36 Q40,-56 34,-26 Q26,-23 18,-28Z" fill="url(#fx-green)" stroke="{G}" stroke-width="1.2" stroke-linejoin="round"/>',
            # Soft pear-shaped body + cream belly + feet + little paws
            f'<path d="M-16,-48 Q-26,-32 -24,-10 Q-16,1 0,1 Q16,1 24,-10 Q26,-32 16,-48Z" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-21" rx="14.5" ry="15.5" fill="url(#fx-cream)"/>',
            '<path d="M-9,-27 H9 M-10,-20 H10 M-8,-13 H8" stroke="#D9A85A" stroke-width="1.15" opacity="0.55" stroke-linecap="round"/>',
            f'<ellipse cx="-13" cy="-1" rx="7.5" ry="4.5" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.15"/>',
            f'<ellipse cx="13" cy="-1" rx="7.5" ry="4.5" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.15"/>',
            f'<ellipse cx="-20" cy="-31" rx="5" ry="6.5" transform="rotate(24 -20 -31)" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.1"/>',
            f'<ellipse cx="20" cy="-31" rx="5" ry="6.5" transform="rotate(-24 20 -31)" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.1"/>',
            # Curved golden horns & soft wide dragon head
            '<path d="M-12,-80 Q-14,-93 -6,-94 Q-4,-86 -5,-78Z" fill="url(#fx-gold)" stroke="#C69436" stroke-width="1.1" stroke-linejoin="round"/>',
            '<path d="M12,-80 Q14,-93 6,-94 Q4,-86 5,-78Z" fill="url(#fx-gold)" stroke="#C69436" stroke-width="1.1" stroke-linejoin="round"/>',
            f'<ellipse cx="0" cy="-64" rx="22" ry="18.5" fill="url(#fx-dragon)" stroke="{G}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-58" rx="13" ry="7.5" fill="#DFF2CC" opacity="0.65"/>',
            *_story_face(
                -65,
                7.6,
                eye_rx=3.1,
                eye_ry=3.8,
                lid="#4A7442",
                brow="#4A7442",
                mouth="#4A7442",
                brows=False,
            ),
            # Floating pastel bubbles
            '<circle cx="32" cy="-66" r="7" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1" opacity="0.9"/>',
            '<circle cx="30" cy="-68.5" r="2" fill="#FFFFFF" opacity="0.7"/>',
            '<circle cx="44" cy="-78" r="9" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1" opacity="0.9"/>',
            '<circle cx="41.5" cy="-81" r="2.5" fill="#FFFFFF" opacity="0.7"/>',
        ]
    )


def _mermaid(out: list[str]) -> None:
    """Gentle Little Mermaid: wavy coral-orange hair, S-curved teal tail with twin fins, golden shell."""
    H = "#BA6A2E"
    out.extend(
        [
            # Flowing wavy back hair
            f'<path d="M-21,-68 Q-31,-46 -26,-22 Q-20,-16 -15,-24 Q-16,-44 -14,-56 H14 Q16,-44 15,-24 Q20,-16 26,-22 Q31,-46 21,-68 Q22,-92 0,-93 Q-22,-92 -21,-68Z" fill="url(#fx-tailOrange)" stroke="{H}" stroke-width="1.25"/>',
            # S-curved mermaid tail + twin tail fins
            '<path d="M-13,-31 Q-16,-14 -8,-4 Q6,4 22,-4 Q32,-10 38,-22 Q29,-16 21,-13 Q14,-16 13,-31Z" fill="url(#fx-tailTeal)" stroke="#4E9A90" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M22,-13 Q34,-24 41,-15 Q34,-6 24,-9 Q34,-1 30,6 Q20,4 16,-4Z" fill="url(#fx-teal)" stroke="#4E9A90" stroke-width="1.15" stroke-linejoin="round"/>',
            '<path d="M-8,-24 Q0,-19 8,-24 M-6,-15 Q2,-10 10,-15" fill="none" stroke="#FFFFFF" stroke-width="1.15" opacity="0.55" stroke-linecap="round"/>',
            # Soft waist & shell top + curved arms
            f'<path d="M-11,-48 Q-14,-40 -13,-31 Q0,-28 13,-31 Q14,-40 11,-48Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.15"/>',
            '<path d="M-13,-39 Q-6,-44 0,-38 Q6,-44 13,-39 Q10,-32 0,-34 Q-10,-32 -13,-39Z" fill="url(#fx-purple)" stroke="#8D7BC0" stroke-width="1.05"/>',
            # Soft curved arms with delicate skin outline
            f'<path d="M-12,-46 Q-24,-40 -23,-26 Q-19,-24 -17,-28 Q-17,-35 -11,-40Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.05" stroke-linejoin="round"/>',
            f'<path d="M12,-46 Q23,-43 27,-35 Q25,-31 21,-33 Q17,-37 11,-40Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.05" stroke-linejoin="round"/>',
            # Soft oval head + bangs + flower hair clip
            *_soft_head(-67, 18.6, 19.6, neck_top=-51, neck_bot=-46),
            *_soft_bangs(
                -67, 18.6, 19.6, "url(#fx-tailOrange)", H, "#FFF0D4", part="side"
            ),
            '<circle cx="15" cy="-80" r="5" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1"/>',
            '<circle cx="15" cy="-80" r="1.8" fill="url(#fx-gold)"/>',
            *_story_face(
                -65, 7.0, eye_rx=3.0, eye_ry=3.7, lid="#6E4424", brow="#9A5C30"
            ),
            # Golden scallop treasure shell held on right
            '<path d="M22,-34 Q22,-46 33,-46 Q44,-46 44,-34 Q40,-27 33,-27 Q26,-27 22,-34Z" fill="url(#fx-gold)" stroke="#C99B3C" stroke-width="1.15"/>',
            '<path d="M33,-28 L27,-43 M33,-28 V-45 M33,-28 L39,-43" stroke="#C99B3C" stroke-width="0.9" opacity="0.6"/>',
        ]
    )


def _maliang(out: list[str]) -> None:
    """Young artist Ma Liang: ancient cross-collar robe, curved sleeves, magic paintbrush."""
    H = "#2E2226"
    out.extend(
        [
            '<ellipse cx="-8" cy="-1.5" rx="6" ry="3.5" fill="#706684" stroke="#534A66" stroke-width="1"/>',
            '<ellipse cx="8" cy="-1.5" rx="6" ry="3.5" fill="#706684" stroke="#534A66" stroke-width="1"/>',
            # Soft ancient robe with sash
            '<path d="M-11,-48 Q-19,-45 -21,-28 L-23,-3 Q0,2 23,-3 L21,-28 Q19,-45 11,-48Z" fill="url(#fx-lavenderCloth)" stroke="#8D7BC0" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-10,-48 L4,-32 L10,-48" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>',
            '<path d="M-20,-24 Q0,-20 20,-24" stroke="#7A68AE" stroke-width="3.6" fill="none" stroke-linecap="round"/>',
            # Curved arms holding magic brush
            '<path d="M-17,-43 Q-26,-35 -24,-20 Q-20,-18 -18,-22Z" fill="url(#fx-lavenderCloth)" stroke="#8D7BC0" stroke-width="1.15"/>',
            f'<circle cx="-22" cy="-19" r="3.5" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            '<path d="M17,-43 Q27,-38 28,-28 Q24,-24 19,-28Z" fill="url(#fx-lavenderCloth)" stroke="#8D7BC0" stroke-width="1.15"/>',
            f'<circle cx="26" cy="-29" r="3.6" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1"/>',
            # Topknot bun + cloth band
            f'<circle cx="0" cy="-92" r="7.5" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.15"/>',
            '<path d="M-7,-88 Q0,-86 7,-88" stroke="url(#fx-blue)" stroke-width="2.4" fill="none" stroke-linecap="round"/>',
            *_soft_head(-68, 18.4, 19.4, neck_top=-52, neck_bot=-46),
            *_soft_bangs(-68, 18.4, 19.4, "url(#fx-hairBlack)", H, "#7D6A68"),
            *_story_face(
                -66, 6.9, eye_rx=3.0, eye_ry=3.6, lid=H, brow=H, open_smile=True
            ),
            # Magic paintbrush with glowing tip
            '<line x1="21" y1="-22" x2="45" y2="-76" stroke="url(#fx-bark)" stroke-width="4.4" stroke-linecap="round"/>',
            '<path d="M42,-73 Q48,-87 53,-92 Q54,-82 50,-70Z" fill="url(#fx-orange)" stroke="#C98A4C" stroke-width="1.1" stroke-linejoin="round"/>',
            _sparkle(53, -95, 4.5, "#FFF3C4", "#E2A940"),
        ]
    )


def _nine_deer(out: list[str]) -> None:
    """Graceful Nine-Color Deer: gentle curved neck, slender legs, colorful cloud spots & branching antlers."""
    D = "#BC9358"
    out.extend(
        [
            # Soft fluffy tail on left
            f'<path d="M-24,-30 Q-34,-36 -31,-26 Q-28,-22 -23,-24Z" fill="url(#fx-cream)" stroke="{D}" stroke-width="1.1"/>',
            # Slender back legs
            f'<path d="M-16,-18 L-18,0 Q-16,2 -13,0 L-12,-16Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            f'<path d="M10,-18 L12,0 Q15,2 17,0 L15,-16Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            # Graceful oval deer body + curved neck flowing into chest
            f'<path d="M-24,-26 Q-26,-39 -8,-40 Q8,-41 18,-36 Q26,-31 24,-20 Q22,-11 0,-11 Q-22,-11 -24,-26Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.3"/>',
            # Slender front legs
            f'<path d="M-10,-16 L-9,1 Q-6,3 -4,1 L-5,-15Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            f'<path d="M14,-16 L16,1 Q19,3 21,1 L19,-15Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            # Graceful neck connecting body to head
            f'<path d="M4,-36 Q5,-50 8,-58 L20,-54 Q18,-42 18,-32Z" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.2"/>',
            # Nine-color auspicious cloud spots on body
            '<circle cx="-11" cy="-27" r="4.6" fill="url(#fx-rose)" opacity="0.9"/>',
            '<circle cx="-1" cy="-22" r="4.8" fill="url(#fx-blue)" opacity="0.9"/>',
            '<circle cx="9" cy="-28" r="4.4" fill="url(#fx-green)" opacity="0.9"/>',
            '<circle cx="-16" cy="-20" r="3.4" fill="url(#fx-gold)" opacity="0.9"/>',
            # Branching golden antlers + gentle deer ears
            '<path d="M6,-80 Q0,-93 -7,-98 M2,-88 L-6,-86 M18,-80 Q24,-93 31,-98 M22,-88 L30,-86" stroke="url(#fx-gold)" stroke-width="2.4" fill="none" stroke-linecap="round"/>',
            f'<ellipse cx="-4" cy="-76" rx="7.5" ry="4" transform="rotate(-24 -4 -76)" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            f'<ellipse cx="28" cy="-76" rx="7.5" ry="4" transform="rotate(24 28 -76)" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.1"/>',
            # Soft deer head (gentle wide oval with cream muzzle)
            f'<ellipse cx="12" cy="-66" rx="16.5" ry="14.5" fill="url(#fx-deer)" stroke="{D}" stroke-width="1.3"/>',
            '<ellipse cx="12" cy="-60" rx="8.5" ry="5.5" fill="url(#fx-cream)"/>',
            '<g transform="translate(12,0)">',
            *_eye(-5.8, -67, 2.7, 3.4, "#7A5230", 1.3),
            *_eye(5.8, -67, 2.7, 3.4, "#7A5230", 1.3),
            '<circle cx="-10.5" cy="-62" r="3.5" fill="url(#xg-blush)"/>',
            '<circle cx="10.5" cy="-62" r="3.5" fill="url(#xg-blush)"/>',
            '<ellipse cx="0" cy="-61.5" rx="2.6" ry="2" fill="#6E482A"/>',
            '<path d="M-3.5,-58 Q0,-55.5 3.5,-58" fill="none" stroke="#8A5A32" stroke-width="1.3" stroke-linecap="round"/>',
            "</g>",
        ]
    )


def _zodiac_mouse(out: list[str]) -> None:
    """Sweet Zodiac Mouse: curled tail, soft paws, big rounded ears, whiskers & red bow."""
    M = "#93A3B6"
    out.extend(
        [
            '<path d="M18,-10 Q38,-12 36,-28 Q34,-34 29,-30" fill="none" stroke="#D9A0A8" stroke-width="2.6" stroke-linecap="round"/>',
            f'<path d="M-15,-42 Q-23,-28 -21,-8 Q-12,2 0,2 Q12,2 21,-8 Q23,-28 15,-42Z" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.3"/>',
            '<ellipse cx="0" cy="-18" rx="12.5" ry="14" fill="url(#fx-cream)"/>',
            f'<ellipse cx="-11" cy="-1" rx="6.5" ry="4" fill="url(#fx-cream)" stroke="{M}" stroke-width="1"/>',
            f'<ellipse cx="11" cy="-1" rx="6.5" ry="4" fill="url(#fx-cream)" stroke="{M}" stroke-width="1"/>',
            f'<ellipse cx="-18" cy="-26" rx="4.5" ry="6.5" transform="rotate(22 -18 -26)" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.05"/>',
            f'<ellipse cx="18" cy="-26" rx="4.5" ry="6.5" transform="rotate(-22 18 -26)" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.05"/>',
            f'<circle cx="-17" cy="-73" r="10.5" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.25"/>',
            f'<circle cx="17" cy="-73" r="10.5" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.25"/>',
            '<circle cx="-17" cy="-73" r="5.6" fill="url(#fx-rose)" opacity="0.8"/>',
            '<circle cx="17" cy="-73" r="5.6" fill="url(#fx-rose)" opacity="0.8"/>',
            # Wide soft cheek mouse face
            f'<ellipse cx="0" cy="-58" rx="20.5" ry="17.5" fill="url(#fx-mouse)" stroke="{M}" stroke-width="1.3"/>',
            '<ellipse cx="0" cy="-52" rx="11" ry="6.5" fill="url(#fx-cream)"/>',
            *_eye(-6.8, -60, 2.9, 3.6, "#6A5C52", 1.35),
            *_eye(6.8, -60, 2.9, 3.6, "#6A5C52", 1.35),
            '<circle cx="-12.5" cy="-55" r="4.2" fill="url(#xg-blush)"/>',
            '<circle cx="12.5" cy="-55" r="4.2" fill="url(#xg-blush)"/>',
            '<ellipse cx="0" cy="-54.5" rx="2.8" ry="2.2" fill="#E3736D"/>',
            '<path d="M-4,-50 Q0,-47 4,-50" fill="none" stroke="#8A6A5A" stroke-width="1.35" stroke-linecap="round"/>',
            '<path d="M-12,-55 L-23,-57 M-12,-52 L-22,-51 M12,-55 L23,-57 M12,-52 L22,-51" stroke="#9AA8BA" stroke-width="1" stroke-linecap="round"/>',
            # Cute red festive bow tie
            '<path d="M-9,-41 Q-4,-39 0,-37 Q-4,-35 -9,-33Z M9,-41 Q4,-39 0,-37 Q4,-35 9,-33Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1" stroke-linejoin="round"/>',
            '<circle cx="0" cy="-37" r="2.2" fill="url(#fx-gold)"/>',
        ]
    )


def _zodiac_trio(out: list[str]) -> None:
    """Three cuddly Zodiac friends together: Little Tiger (left), Little Bunny (center), Little Dragon (right)."""
    # Left mini tiger
    out.extend(
        [
            '<g transform="translate(-25,0) scale(0.76)">',
            '<ellipse cx="0" cy="-22" rx="18" ry="20" fill="url(#xg-fur)" stroke="#B96F2D" stroke-width="1.4"/>',
            '<ellipse cx="0" cy="-19" rx="10" ry="11" fill="url(#xg-cream)"/>',
            '<circle cx="-13" cy="-64" r="6.5" fill="url(#xg-fur)" stroke="#B96F2D" stroke-width="1.3"/>',
            '<circle cx="13" cy="-64" r="6.5" fill="url(#xg-fur)" stroke="#B96F2D" stroke-width="1.3"/>',
            '<circle cx="-13" cy="-64" r="3" fill="#F3B8B0"/><circle cx="13" cy="-64" r="3" fill="#F3B8B0"/>',
            '<ellipse cx="0" cy="-52" rx="18" ry="15.5" fill="url(#xg-fur)" stroke="#B96F2D" stroke-width="1.4"/>',
            '<path d="M-5,-64 H5 M-4,-60 H4 M0,-65 V-58" stroke="#8C4E22" stroke-width="1.6" stroke-linecap="round"/>',
            '<ellipse cx="0" cy="-47" rx="9" ry="5.5" fill="url(#xg-cream)"/>',
            *_eye(-6.2, -53, 2.5, 3.1, "#5A371F", 1.3),
            *_eye(6.2, -53, 2.5, 3.1, "#5A371F", 1.3),
            '<circle cx="-11" cy="-48" r="3.6" fill="url(#xg-blush)"/><circle cx="11" cy="-48" r="3.6" fill="url(#xg-blush)"/>',
            '<ellipse cx="0" cy="-49" rx="2.4" ry="1.8" fill="#6E4026"/>',
            '<path d="M-3.5,-45.5 Q0,-43 3.5,-45.5" fill="none" stroke="#7A4526" stroke-width="1.3" stroke-linecap="round"/>',
            "</g>",
            # Right mini dragon
            '<g transform="translate(25,0) scale(0.76)">',
            '<ellipse cx="0" cy="-22" rx="18" ry="20" fill="url(#fx-dragon)" stroke="#5A8E5C" stroke-width="1.4"/>',
            '<ellipse cx="0" cy="-19" rx="10" ry="11" fill="url(#fx-cream)"/>',
            '<path d="M-10,-65 Q-12,-76 -5,-76 Q-3,-70 -4,-64Z M10,-65 Q12,-76 5,-76 Q3,-70 4,-64Z" fill="url(#fx-gold)" stroke="#C69436" stroke-width="1.1"/>',
            '<ellipse cx="0" cy="-52" rx="18" ry="15.5" fill="url(#fx-dragon)" stroke="#5A8E5C" stroke-width="1.4"/>',
            *_eye(-6.2, -53, 2.5, 3.1, "#4A7442", 1.3),
            *_eye(6.2, -53, 2.5, 3.1, "#4A7442", 1.3),
            '<circle cx="-11" cy="-48" r="3.6" fill="url(#xg-blush)"/><circle cx="11" cy="-48" r="3.6" fill="url(#xg-blush)"/>',
            '<path d="M-3.8,-46.5 Q0,-43.5 3.8,-46.5" fill="none" stroke="#4A7442" stroke-width="1.4" stroke-linecap="round"/>',
            "</g>",
            # Center mini bunny slightly in front
            '<g transform="translate(0,2) scale(0.84)">',
            '<ellipse cx="0" cy="-21" rx="17" ry="19" fill="url(#xg-bunnyfur)" stroke="#C9A98D" stroke-width="1.4"/>',
            '<ellipse cx="0" cy="-18" rx="9.5" ry="11" fill="url(#xg-cream)"/>',
            '<path d="M-9,-63 Q-14,-86 -7,-94 Q-1,-86 -3,-63Z" fill="url(#xg-bunnyfur)" stroke="#C9A98D" stroke-width="1.2"/>',
            '<path d="M9,-63 Q14,-86 7,-94 Q1,-86 3,-63Z" fill="url(#xg-bunnyfur)" stroke="#C9A98D" stroke-width="1.2"/>',
            '<path d="M-7.5,-66 Q-10,-82 -6.5,-88 Q-3.5,-82 -4.5,-66Z" fill="#F3B8B0"/>',
            '<path d="M7.5,-66 Q10,-82 6.5,-88 Q3.5,-82 4.5,-66Z" fill="#F3B8B0"/>',
            '<ellipse cx="0" cy="-51" rx="18" ry="15.5" fill="url(#xg-bunnyfur)" stroke="#C9A98D" stroke-width="1.4"/>',
            *_eye(-6.2, -52, 2.5, 3.1, "#7A5A3E", 1.3),
            *_eye(6.2, -52, 2.5, 3.1, "#7A5A3E", 1.3),
            '<circle cx="-11" cy="-47" r="3.6" fill="url(#xg-blush)"/><circle cx="11" cy="-47" r="3.6" fill="url(#xg-blush)"/>',
            '<path d="M-2.6,-48 Q0,-50 2.6,-48 Q1.4,-45 0,-45 Q-1.4,-45 -2.6,-48Z" fill="#EC8F88"/>',
            '<path d="M-3.5,-43.5 Q0,-41 3.5,-43.5" fill="none" stroke="#8A6A50" stroke-width="1.3" stroke-linecap="round"/>',
            "</g>",
        ]
    )


def _pangu_giant(out: list[str]) -> None:
    """Kind Grandpa Pangu: warm beard, silver hair, leaf-draped robe, arms lifting the sky arc."""
    S = "#8DA2BA"
    out.extend(
        [
            # Rainbow sky arc gently held aloft
            '<path d="M-28,-96 Q0,-112 28,-96" fill="none" stroke="url(#fx-blue)" stroke-width="4" stroke-linecap="round" opacity="0.85"/>',
            '<path d="M-24,-93 Q0,-106 24,-93" fill="none" stroke="url(#fx-gold)" stroke-width="2.2" stroke-linecap="round" opacity="0.8"/>',
            # Flowing silver back hair
            f'<path d="M-23,-74 Q-25,-98 0,-99 Q25,-98 23,-74 Q26,-52 20,-42 H-20 Q-26,-52 -23,-74Z" fill="url(#fx-hairSilver)" stroke="{S}" stroke-width="1.2"/>',
            # Soft boots + broad gentle leaf-trimmed tunic
            '<ellipse cx="-10" cy="-1.5" rx="7" ry="4" fill="#8C6E4E" stroke="#6B5238" stroke-width="1.1"/>',
            '<ellipse cx="10" cy="-1.5" rx="7" ry="4" fill="#8C6E4E" stroke="#6B5238" stroke-width="1.1"/>',
            '<path d="M-14,-52 Q-26,-48 -28,-32 Q-29,-16 -24,-3 Q0,2 24,-3 Q29,-16 28,-32 Q26,-48 14,-52Z" fill="url(#fx-green)" stroke="#5E8F5C" stroke-width="1.35" stroke-linejoin="round"/>',
            '<path d="M-26,-31 Q0,-20 26,-31" fill="none" stroke="url(#fx-gold)" stroke-width="4.2" stroke-linecap="round"/>',
            '<path d="M-20,-9 Q-12,-15 -6,-9 Q0,-15 6,-9 Q12,-15 20,-9" fill="none" stroke="#4D7E4C" stroke-width="1.4" stroke-linecap="round"/>',
            # Arms gently raised toward the sky
            f'<path d="M-22,-46 Q-34,-54 -34,-70 Q-28,-72 -25,-66 Q-25,-56 -19,-50Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.15"/>',
            f'<path d="M22,-46 Q34,-54 34,-70 Q28,-72 25,-66 Q25,-56 19,-50Z" fill="url(#xg-face)" stroke="{SKIN_LINE}" stroke-width="1.15"/>',
            # Warm face + silver bangs + soft fluffy beard
            *_soft_head(-73, 20.0, 20.5, neck_top=-56, neck_bot=-50),
            *_soft_bangs(-73, 20.0, 20.5, "url(#fx-hairSilver)", S, "#FFFFFF"),
            f'<path d="M-14,-61 Q-12,-48 0,-45 Q12,-48 14,-61 Q6,-56 0,-57 Q-6,-56 -14,-61Z" fill="url(#fx-hairSilver)" stroke="{S}" stroke-width="1.05" opacity="0.92"/>',
            *_story_face(
                -72,
                7.2,
                eye_rx=3.0,
                eye_ry=3.6,
                lid="#5A6674",
                brow="#8C99A8",
                mouth="#B4544C",
            ),
        ]
    )


def _jingwei_bird(out: list[str]) -> None:
    """Brave little Jingwei bird: streamlined plump body, feathered wings, tiny feet, pink pebble."""
    B = "#6E8EBA"
    out.extend(
        [
            # Tiny bird legs & feet
            '<path d="M-7,-10 L-8,0 M-11,0 L-5,0 M7,-10 L8,0 M5,0 L11,0" stroke="#D0843E" stroke-width="2" stroke-linecap="round"/>',
            # Little tail feathers
            f'<path d="M-20,-24 Q-34,-28 -36,-18 Q-28,-14 -18,-18Z" fill="url(#fx-bird)" stroke="{B}" stroke-width="1.15"/>',
            # Raised feathered wings
            f'<path d="M-18,-36 Q-42,-58 -36,-28 Q-28,-22 -18,-26Z" fill="url(#fx-bird)" stroke="{B}" stroke-width="1.25" stroke-linejoin="round"/>',
            f'<path d="M18,-36 Q42,-58 36,-28 Q28,-22 18,-26Z" fill="url(#fx-bird)" stroke="{B}" stroke-width="1.25" stroke-linejoin="round"/>',
            # Plump teardrop bird body + cream chest
            f'<ellipse cx="0" cy="-29" rx="23" ry="19" fill="url(#fx-bird)" stroke="{B}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-26" rx="14" ry="12.5" fill="url(#fx-cream)"/>',
            # Head crest + golden bird head
            '<path d="M-3,-75 Q-6,-86 1,-84 Q6,-86 4,-74Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1"/>',
            '<ellipse cx="0" cy="-58" rx="18.5" ry="16.5" fill="url(#fx-gold)" stroke="#C69436" stroke-width="1.3"/>',
            *_eye(-6.6, -60, 2.9, 3.5, "#6E4A24", 1.35),
            *_eye(6.6, -60, 2.9, 3.5, "#6E4A24", 1.35),
            '<circle cx="-12" cy="-55" r="3.8" fill="url(#xg-blush)"/><circle cx="12" cy="-55" r="3.8" fill="url(#xg-blush)"/>',
            # Cute beak holding a bright pink pebble
            '<path d="M-1,-54 Q8,-55 15,-51 Q8,-47 -1,-49Z" fill="url(#fx-orange)" stroke="#C67C32" stroke-width="1.1" stroke-linejoin="round"/>',
            '<ellipse cx="19" cy="-50.5" rx="5.2" ry="4.4" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1"/>',
            '<circle cx="17.5" cy="-52" r="1.4" fill="#FFFFFF" opacity="0.7"/>',
        ]
    )


def _little_fox(out: list[str]) -> None:
    """Sweet sitting Little Fox: fluffy white-tipped tail, furry ears, soft wide fox cheeks & neat paws."""
    F = "#C26E28"
    out.extend(
        [
            # Big fluffy curled tail with cream tip
            f'<path d="M12,-10 Q46,-30 42,-8 Q38,5 14,-4Z" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M32,-18 Q43,-18 41,-8 Q36,-3 30,-7Z" fill="url(#fx-cream)"/>',
            # Sitting pear-shaped body + cream bib + neat paws
            f'<path d="M-14,-44 Q-24,-28 -22,-8 Q-14,2 0,2 Q14,2 22,-8 Q24,-28 14,-44Z" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-21" rx="12" ry="15" fill="url(#fx-cream)"/>',
            f'<ellipse cx="-9.5" cy="-1.5" rx="6.2" ry="4" fill="#5A3E30" stroke="{F}" stroke-width="0.9"/>',
            f'<ellipse cx="9.5" cy="-1.5" rx="6.2" ry="4" fill="#5A3E30" stroke="{F}" stroke-width="0.9"/>',
            f'<ellipse cx="-16" cy="-24" rx="4.5" ry="7" transform="rotate(14 -16 -24)" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.05"/>',
            f'<ellipse cx="16" cy="-24" rx="4.5" ry="7" transform="rotate(-14 16 -24)" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.05"/>',
            # Tapered fox ears
            f'<path d="M-17,-70 Q-23,-92 -14,-96 Q-5,-86 -4,-74Z" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.25" stroke-linejoin="round"/>',
            f'<path d="M17,-70 Q23,-92 14,-96 Q5,-86 4,-74Z" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.25" stroke-linejoin="round"/>',
            '<path d="M-14,-74 Q-17,-87 -13,-90 Q-8,-84 -7,-75Z" fill="#F5C0B4"/>',
            '<path d="M14,-74 Q17,-87 13,-90 Q8,-84 7,-75Z" fill="#F5C0B4"/>',
            # Wide soft fox face with cream lower cheeks
            f'<path d="M-22,-60 Q-21,-79 0,-79 Q21,-79 22,-60 Q21,-45 0,-43 Q-21,-45 -22,-60Z" fill="url(#fx-foxfur)" stroke="{F}" stroke-width="1.35"/>',
            '<path d="M-20,-57 Q-10,-62 0,-56 Q10,-62 20,-57 Q18,-45 0,-43.5 Q-18,-45 -20,-57Z" fill="url(#fx-cream)"/>',
            *_eye(-7.4, -63, 3.0, 3.6, "#6E4222", 1.35),
            *_eye(7.4, -63, 3.0, 3.6, "#6E4222", 1.35),
            '<circle cx="-13.5" cy="-57" r="4.2" fill="url(#xg-blush)"/><circle cx="13.5" cy="-57" r="4.2" fill="url(#xg-blush)"/>',
            '<ellipse cx="0" cy="-56.5" rx="3" ry="2.2" fill="#4E3626"/>',
            '<path d="M0,-54.3 v1.8 M-4.5,-50.5 q2.25,2.8 4.5,0 q2.25,2.8 4.5,0" stroke="#7A4C2C" stroke-width="1.35" fill="none" stroke-linecap="round"/>',
        ]
    )


def _snowman(out: list[str]) -> None:
    """Cozy Snowman: soft slightly-squashed snowballs, knit beanie, twig arms, cozy scarf."""
    S = "#9BBAD8"
    out.extend(
        [
            # Friendly twig arms
            '<path d="M-21,-32 Q-32,-38 -36,-46 M-31,-41 L-37,-38" stroke="#9A7048" stroke-width="2.6" fill="none" stroke-linecap="round"/>',
            '<path d="M21,-32 Q32,-38 36,-46 M31,-41 L37,-38" stroke="#9A7048" stroke-width="2.6" fill="none" stroke-linecap="round"/>',
            # Soft squashed snowballs (not sterile geometry)
            f'<ellipse cx="0" cy="-21" rx="25" ry="22" fill="url(#fx-white)" stroke="{S}" stroke-width="1.35"/>',
            f'<ellipse cx="0" cy="-56" rx="19.5" ry="17.5" fill="url(#fx-white)" stroke="{S}" stroke-width="1.35"/>',
            # Knit beanie cap + pom-pom
            '<path d="M-16,-68 Q-12,-86 0,-86 Q12,-86 16,-68 Q0,-64 -16,-68Z" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.2"/>',
            '<rect x="-17.5" y="-71" width="35" height="6.5" rx="3.2" fill="url(#fx-white)" stroke="#C0708C" stroke-width="1"/>',
            '<circle cx="0" cy="-88" r="4.5" fill="url(#fx-white)" stroke="#C0708C" stroke-width="1"/>',
            # Cozy blue scarf
            '<path d="M-17,-43 Q0,-37 17,-43 Q18,-36 16,-35 Q0,-31 -16,-35 Q-18,-36 -17,-43Z" fill="url(#fx-blue)" stroke="#5E8AC4" stroke-width="1.1"/>',
            '<path d="M6,-37 Q14,-30 12,-17 L5,-19 Q7,-28 2,-36Z" fill="url(#fx-ice)" stroke="#5E8AC4" stroke-width="1"/>',
            *_eye(-6.6, -58, 2.8, 3.4, "#5E7EA4", 1.35),
            *_eye(6.6, -58, 2.8, 3.4, "#5E7EA4", 1.35),
            '<circle cx="-12" cy="-53" r="3.8" fill="url(#xg-blush)"/><circle cx="12" cy="-53" r="3.8" fill="url(#xg-blush)"/>',
            '<path d="M0,-57 Q8,-55 15,-53 Q8,-50 0,-52Z" fill="url(#fx-orange)" stroke="#C98A4C" stroke-width="0.95" stroke-linejoin="round"/>',
            '<path d="M-5,-49 Q0,-45.5 5,-49" fill="none" stroke="#6E5A4C" stroke-width="1.4" stroke-linecap="round"/>',
            '<circle cx="0" cy="-24" r="2.6" fill="#5A6674"/><circle cx="0" cy="-13" r="2.6" fill="#5A6674"/>',
        ]
    )


def _ocean_girl(out: list[str]) -> None:
    """Sunny Ocean Girl: wavy dark curls, hibiscus blossom, warm sun-kissed skin, woven island dress."""
    H = "#2E2226"
    SL = "#BD845A"
    out.extend(
        [
            # Lush wavy island hair flowing behind
            f'<path d="M-22,-68 Q-33,-48 -26,-26 Q-22,-18 -14,-22 Q-18,-42 -15,-54 H15 Q18,-42 14,-22 Q22,-18 26,-26 Q33,-48 22,-68 Q23,-94 0,-95 Q-23,-94 -22,-68Z" fill="url(#fx-hairBlack)" stroke="{H}" stroke-width="1.25"/>',
            # Little bare feet
            f'<ellipse cx="-8" cy="-1" rx="5.5" ry="3.2" fill="url(#fx-skinWarm)" stroke="{SL}" stroke-width="1"/>',
            f'<ellipse cx="8" cy="-1" rx="5.5" ry="3.2" fill="url(#fx-skinWarm)" stroke="{SL}" stroke-width="1"/>',
            # Island woven dress + coral sash
            '<path d="M-11,-48 Q-18,-45 -18,-30 L-23,-4 Q0,2 23,-4 L18,-30 Q18,-45 11,-48Z" fill="url(#fx-sand)" stroke="#C69D5E" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-19,-24 Q0,-20 19,-24 L20,-16 Q0,-12 -20,-16Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1"/>',
            '<path d="M-18,-8 Q-9,-12 0,-8 Q9,-12 18,-8" fill="none" stroke="#C69D5E" stroke-width="1.2" opacity="0.7"/>',
            # Warm sun-kissed curved arms with delicate outline
            f'<path d="M-15,-45 Q-27,-38 -26,-23 Q-22,-20 -19,-24 Q-19,-32 -14,-38Z" fill="url(#fx-skinWarm)" stroke="{SL}" stroke-width="1.05" stroke-linejoin="round"/>',
            f'<path d="M15,-45 Q27,-45 32,-54 Q30,-58 26,-55 Q22,-48 14,-39Z" fill="url(#fx-skinWarm)" stroke="{SL}" stroke-width="1.05" stroke-linejoin="round"/>',
            f'<circle cx="30.5" cy="-54.5" r="3.4" fill="url(#fx-skinWarm)" stroke="{SL}" stroke-width="0.95"/>',
            # Soft warm-tan oval head + neck + bangs + hibiscus flower
            *_soft_head(
                -68,
                18.6,
                19.6,
                fill="url(#fx-skinWarm)",
                stroke=SL,
                neck_top=-52,
                neck_bot=-46,
            ),
            *_soft_bangs(
                -68, 18.6, 19.6, "url(#fx-hairBlack)", H, "#7D6A68", part="side"
            ),
            '<circle cx="17" cy="-80" r="6.8" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1"/>',
            '<circle cx="17" cy="-80" r="2.4" fill="url(#fx-gold)"/>',
            *_story_face(
                -66, 7.0, eye_rx=3.0, eye_ry=3.7, lid=H, brow=H, open_smile=True
            ),
        ]
    )


def _lion_cub(out: list[str]) -> None:
    """Fluffy Lion Cub: scalloped petal mane (no dashed circle!), soft sitting body, tail tuft."""
    L = "#BD893A"
    # 12-lobe organic scalloped fluffy mane
    pts = []
    for i in range(12):
        a0 = i * math.tau / 12
        a1 = (i + 0.5) * math.tau / 12
        a2 = (i + 1) * math.tau / 12
        x0, y0 = 23.0 * math.cos(a0), -63 + 22.0 * math.sin(a0)
        xm, ym = 31.5 * math.cos(a1), -63 + 30.0 * math.sin(a1)
        x2, y2 = 23.0 * math.cos(a2), -63 + 22.0 * math.sin(a2)
        if i == 0:
            pts.append(f"M{_f1(x0)},{_f1(y0)}")
        pts.append(f"Q{_f1(xm)},{_f1(ym)} {_f1(x2)},{_f1(y2)}")
    mane_d = " ".join(pts) + " Z"
    out.extend(
        [
            # Curled lion tail with caramel tuft
            '<path d="M18,-14 Q36,-14 34,-30" fill="none" stroke="#E0A546" stroke-width="3.6" stroke-linecap="round"/>',
            '<ellipse cx="34" cy="-34" rx="5" ry="6.5" fill="url(#fx-mane)" stroke="#A65E22" stroke-width="1"/>',
            # Soft sitting cub body + cream tummy + paws
            f'<path d="M-15,-43 Q-24,-28 -22,-8 Q-14,2 0,2 Q14,2 22,-8 Q24,-28 15,-43Z" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-20" rx="13" ry="14.5" fill="url(#fx-cream)"/>',
            f'<ellipse cx="-11" cy="-1.5" rx="6.8" ry="4.2" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.1"/>',
            f'<ellipse cx="11" cy="-1.5" rx="6.8" ry="4.2" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.1"/>',
            # Organic scalloped fluffy mane
            f'<path d="{mane_d}" fill="url(#fx-mane)" stroke="#B06626" stroke-width="1.25" stroke-linejoin="round"/>',
            # Soft round ears + wide cub face
            f'<circle cx="-15" cy="-80" r="6.8" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.15"/>',
            f'<circle cx="15" cy="-80" r="6.8" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.15"/>',
            '<circle cx="-15" cy="-80" r="3.4" fill="url(#fx-cream)"/><circle cx="15" cy="-80" r="3.4" fill="url(#fx-cream)"/>',
            f'<ellipse cx="0" cy="-63" rx="20.5" ry="18.2" fill="url(#fx-lion)" stroke="{L}" stroke-width="1.35"/>',
            '<ellipse cx="-6.5" cy="-56" rx="7" ry="5.5" fill="url(#fx-cream)"/>',
            '<ellipse cx="6.5" cy="-56" rx="7" ry="5.5" fill="url(#fx-cream)"/>',
            *_eye(-7.2, -64, 3.0, 3.6, "#6E4222", 1.35),
            *_eye(7.2, -64, 3.0, 3.6, "#6E4222", 1.35),
            '<circle cx="-13" cy="-58.5" r="4.2" fill="url(#xg-blush)"/><circle cx="13" cy="-58.5" r="4.2" fill="url(#xg-blush)"/>',
            '<path d="M-3.6,-58.5 Q0,-60.5 3.6,-58.5 Q2,-54.2 0,-54.2 Q-2,-54.2 -3.6,-58.5Z" fill="#7A4828"/>',
            '<path d="M0,-54.2 v2.0 M-5,-50.5 q2.5,3 5,0 q2.5,3 5,0" stroke="#7A4828" stroke-width="1.35" fill="none" stroke-linecap="round"/>',
        ]
    )


def _red_panda(out: list[str]) -> None:
    """Cute Red Panda: ringed fluffy tail, white ear rims, cream brows & cheek markings, neat paws."""
    R = "#AA5C28"
    out.extend(
        [
            # Fluffy ringed tail curving up
            f'<path d="M14,-14 Q46,-28 45,-10 Q42,4 16,-4Z" fill="url(#fx-redpanda)" stroke="{R}" stroke-width="1.25" stroke-linejoin="round"/>',
            '<path d="M24,-18 Q26,-11 23,-5 M33,-20 Q35,-12 32,-4 M40,-17 Q42,-10 39,-6" stroke="#8C421C" stroke-width="3.2" fill="none" stroke-linecap="round" opacity="0.72"/>',
            # Sitting body + dark brown belly/legs + front paws
            f'<path d="M-15,-43 Q-25,-28 -23,-8 Q-14,2 0,2 Q14,2 23,-8 Q25,-28 15,-43Z" fill="url(#fx-redpanda)" stroke="{R}" stroke-width="1.35"/>',
            '<ellipse cx="0" cy="-16" rx="13" ry="13" fill="#6E4432" opacity="0.82"/>',
            f'<ellipse cx="-11" cy="-1.5" rx="6.8" ry="4.2" fill="#5C382A" stroke="{R}" stroke-width="0.9"/>',
            f'<ellipse cx="11" cy="-1.5" rx="6.8" ry="4.2" fill="#5C382A" stroke="{R}" stroke-width="0.9"/>',
            f'<ellipse cx="-17" cy="-24" rx="4.5" ry="7" transform="rotate(18 -17 -24)" fill="#5C382A" stroke="{R}" stroke-width="0.9"/>',
            f'<ellipse cx="17" cy="-24" rx="4.5" ry="7" transform="rotate(-18 17 -24)" fill="#5C382A" stroke="{R}" stroke-width="0.9"/>',
            # White-rimmed rounded ears
            f'<circle cx="-15.5" cy="-78" r="7.5" fill="url(#fx-cream)" stroke="{R}" stroke-width="1.2"/>',
            f'<circle cx="15.5" cy="-78" r="7.5" fill="url(#fx-cream)" stroke="{R}" stroke-width="1.2"/>',
            '<circle cx="-15.5" cy="-78" r="3.8" fill="url(#fx-redpanda)"/><circle cx="15.5" cy="-78" r="3.8" fill="url(#fx-redpanda)"/>',
            # Wide fluffy face + signature cream eyebrows & cheeks
            f'<ellipse cx="0" cy="-62" rx="21.5" ry="18.2" fill="url(#fx-redpanda)" stroke="{R}" stroke-width="1.35"/>',
            '<ellipse cx="-7.5" cy="-71" rx="4.2" ry="2.4" fill="url(#fx-cream)"/>',
            '<ellipse cx="7.5" cy="-71" rx="4.2" ry="2.4" fill="url(#fx-cream)"/>',
            '<ellipse cx="0" cy="-54.5" rx="13.5" ry="8" fill="url(#fx-cream)"/>',
            *_eye(-7.5, -63, 3.0, 3.6, "#5C3622", 1.35),
            *_eye(7.5, -63, 3.0, 3.6, "#5C3622", 1.35),
            '<circle cx="-13.5" cy="-58" r="4.0" fill="url(#xg-blush)"/><circle cx="13.5" cy="-58" r="4.0" fill="url(#xg-blush)"/>',
            '<ellipse cx="0" cy="-57" rx="2.8" ry="2.1" fill="#4E3224"/>',
            '<path d="M0,-54.8 v1.8 M-4.5,-51 q2.25,2.8 4.5,0 q2.25,2.8 4.5,0" stroke="#6E4228" stroke-width="1.35" fill="none" stroke-linecap="round"/>',
        ]
    )


def _flying_elephant(out: list[str]) -> None:
    """Sweet Flying Elephant: soft fan-shaped flapping ears, gentle curled trunk, little feet & cap."""
    E = "#869FB6"
    out.extend(
        [
            # Organic fan-shaped elephant ears (not rigid ovals)
            f'<path d="M-15,-74 Q-46,-82 -48,-58 Q-46,-36 -26,-38 Q-16,-44 -14,-56Z" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M-19,-68 Q-38,-72 -39,-57 Q-38,-43 -25,-45 Q-19,-49 -17,-58Z" fill="url(#fx-rose)" opacity="0.52"/>',
            f'<path d="M15,-74 Q46,-82 48,-58 Q46,-36 26,-38 Q16,-44 14,-56Z" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.3" stroke-linejoin="round"/>',
            '<path d="M19,-68 Q38,-72 39,-57 Q38,-43 25,-45 Q19,-49 17,-58Z" fill="url(#fx-rose)" opacity="0.52"/>',
            # Soft plump body + feet + cute ruffled collar
            f'<path d="M-16,-43 Q-25,-28 -23,-8 Q-14,2 0,2 Q14,2 23,-8 Q25,-28 16,-43Z" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.35"/>',
            f'<ellipse cx="-11" cy="-1.5" rx="7" ry="4.5" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.1"/>',
            f'<ellipse cx="11" cy="-1.5" rx="7" ry="4.5" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.1"/>',
            '<path d="M-16,-42 Q-8,-36 0,-40 Q8,-36 16,-42 L18,-34 Q8,-29 0,-33 Q-8,-29 -18,-34Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1"/>',
            # Soft wide elephant head + circus cap
            f'<ellipse cx="0" cy="-61" rx="20.5" ry="18.2" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.35"/>',
            '<path d="M-10,-78 Q0,-96 10,-78 Q0,-75 -10,-78Z" fill="url(#fx-gold)" stroke="#C69436" stroke-width="1.1" stroke-linejoin="round"/>',
            *_eye(-7.5, -63, 3.0, 3.7, "#4E5E70", 1.35),
            *_eye(7.5, -63, 3.0, 3.7, "#4E5E70", 1.35),
            '<circle cx="-13.5" cy="-57" r="4.0" fill="url(#xg-blush)"/><circle cx="13.5" cy="-57" r="4.0" fill="url(#xg-blush)"/>',
            # Curled playful trunk (filled tapered path, not a stiff line)
            f'<path d="M-3.5,-57 Q5,-54 11,-48 Q15,-41 8,-36 Q3,-35 2,-39 Q6,-41 5,-45 Q1,-49 -4,-51Z" fill="url(#fx-elephant)" stroke="{E}" stroke-width="1.2" stroke-linejoin="round"/>',
        ]
    )


def _teacup(out: list[str]) -> None:
    """Storybook porcelain Teacup: graceful curved silhouette, saucer, scalloped gold rim & warm steam."""
    G = "#C49546"
    out.extend(
        [
            # Soft steam curls above rim
            '<path d="M-7,-62 Q-11,-70 -6,-76 M6,-64 Q10,-72 5,-78" fill="none" stroke="#DFC7A8" stroke-width="1.6" stroke-linecap="round" opacity="0.72"/>',
            # Graceful saucer
            f'<ellipse cx="0" cy="-3.5" rx="30" ry="7" fill="url(#fx-cream)" stroke="{G}" stroke-width="1.25"/>',
            '<ellipse cx="0" cy="-4.5" rx="18" ry="3.4" fill="#EFE0C6" opacity="0.6"/>',
            # Curved porcelain handle
            f'<path d="M19,-45 Q35,-46 35,-30 Q35,-16 17,-18" fill="none" stroke="{G}" stroke-width="3.4" stroke-linecap="round"/>',
            '<path d="M19,-45 Q33,-45 33,-30 Q33,-18 17,-18" fill="none" stroke="#FFFBF2" stroke-width="1.4" stroke-linecap="round"/>',
            # Soft curved porcelain cup body (bell-shaped, not a rigid trapezoid)
            f'<path d="M-23,-53 Q-23,-20 -15,-8 Q0,-3 15,-8 Q23,-20 23,-53 Q0,-49 -23,-53Z" fill="url(#fx-white)" stroke="{G}" stroke-width="1.35" stroke-linejoin="round"/>',
            '<ellipse cx="0" cy="-53" rx="23" ry="4.5" fill="url(#fx-cream)" stroke="'
            + G
            + '" stroke-width="1.15"/>',
            '<path d="M-20,-45 Q0,-41 20,-45" fill="none" stroke="url(#fx-rose)" stroke-width="3.2" stroke-linecap="round"/>',
            '<path d="M-16,-15 Q0,-10 16,-15" fill="none" stroke="#E0B6C2" stroke-width="1.3" opacity="0.7" stroke-linecap="round"/>',
            *_story_face(
                -30,
                7.2,
                eye_rx=3.0,
                eye_ry=3.7,
                lid="#7A5442",
                brow="#9A7058",
                brows=False,
            ),
        ]
    )


def _bear(out: list[str]) -> None:
    """Finalized Pudding Bear ported from little/fine.js bearFine() with warm coral scarf."""
    D, L = "#AD7E4E", "#FFEBC8"

    def ear(m: int) -> str:
        return (
            f'<g transform="scale({m},1)">'
            f'<circle cx="-50" cy="-44" r="21" fill="url(#xg-bearfur)" stroke="{D}" stroke-width="2.2"/>'
            '<circle cx="-50" cy="-44" r="11.5" fill="url(#xg-bearbelly)"/>'
            '<path d="M-58,-51 q4,-5 9,-6" stroke="#FFF4DE" stroke-width="2.4" fill="none" stroke-linecap="round" opacity="0.85"/></g>'
        )

    def eye(x: float) -> str:
        return (
            f'<ellipse cx="{_f1(x)}" cy="-4" rx="10" ry="11.5" fill="url(#xg-iris)"/>'
            f'<circle cx="{_f1(x + 3.6)}" cy="-8.5" r="3.7" fill="#FFFFFF"/>'
            f'<circle cx="{_f1(x - 3.6)}" cy="1.4" r="1.7" fill="#FFFFFF" opacity="0.8"/>'
            f'<path d="{_lid_path(x, -4, 10, 11.5)}" stroke="#7A5230" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
        )

    out.append('<g transform="translate(0,-62) scale(0.39)">')
    out.extend(
        [
            _furry_fine(0, 100, 53, 56, "xg-bearfur", D, L, "brBody", 46),
            '<ellipse cy="110" rx="33" ry="39" fill="url(#xg-bearbelly)"/>',
            '<path d="M-14,84 q3,7 7,8 M3,80 q2,8 7,9 M-8,100 q3,7 7,8 M12,98 q2,7 5,8" stroke="#D8B282" stroke-width="2" fill="none" stroke-linecap="round"/>',
            _furry_fine(-48, 92, 14, 28, "xg-bearfur", D, L, "brArmL", 14, 18),
            _furry_fine(48, 92, 14, 28, "xg-bearfur", D, L, "brArmR", 14, -18),
            *(
                f'<ellipse cx="{x}" cy="150" rx="25" ry="16" fill="url(#xg-bearfur)" stroke="{D}" stroke-width="2.2"/>'
                f'<g fill="#C98A5E"><ellipse cx="{x}" cy="154" rx="8.5" ry="6"/>'
                f'<circle cx="{x - 12}" cy="145.5" r="3.2"/><circle cx="{x}" cy="142.5" r="3.2"/><circle cx="{x + 12}" cy="145.5" r="3.2"/></g>'
                for x in (-34, 34)
            ),
            # Cozy coral scarf tucked at neck
            '<path d="M-46,48 Q0,64 46,48 Q50,64 44,68 Q0,80 -44,68 Q-50,64 -46,48Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="2"/>',
            '<path d="M18,62 Q32,78 28,102 L12,98 Q14,80 6,66Z" fill="url(#fx-red)" stroke="#B75E54" stroke-width="1.8"/>',
            ear(-1),
            ear(1),
            _furry_fine(0, 0, 68, 58, "xg-bearfur", D, L, "brHead", 76),
            '<ellipse cy="24" rx="32" ry="24" fill="url(#xg-bearbelly)"/>',
            eye(-26),
            eye(26),
            '<circle cx="-44" cy="18" r="15" fill="url(#xg-blush)"/>',
            '<circle cx="44" cy="18" r="15" fill="url(#xg-blush)"/>',
            '<path d="M-10,10 Q0,6 10,10 Q9,19 0,21 Q-9,19 -10,10Z" fill="#6B4630"/>',
            '<path d="M-5,11 q4,-2 7,0" stroke="#FFFFFF" stroke-width="2" opacity="0.55" fill="none" stroke-linecap="round"/>',
            '<path d="M0,21 v5 M-13,28 q6.5,8 13,0 q6.5,8 13,0" stroke="#7A5230" stroke-width="2.8" fill="none" stroke-linecap="round"/>',
        ]
    )
    out.append("</g>")


def _draw_character(kind: str, cx: float, cy: float, label: str = "") -> list[str]:
    """Draw a Q-version watercolor-storybook character centered at cx, standing at cy."""
    out: list[str] = [
        f'<g transform="translate({_f1(cx)},{_f1(cy)})">',
        _ground_shadow(),
    ]
    if kind == "xiangxiang":
        _xiangxiang(out)
    elif kind == "mom":
        _mum(out)
    elif kind == "dad":
        _dad(out)
    elif kind == "mom_dad":
        _mom_dad(out)
    elif kind == "snow_princess":
        _snow_princess(out)
    elif kind == "nezha":
        _nezha(out)
    elif kind == "wukong":
        _wukong(out)
    elif kind == "nuwa":
        _nuwa(out)
    elif kind == "mulan":
        _mulan(out)
    elif kind == "change":
        _change(out)
    elif kind == "rabbit_detective":
        _rabbit_detective(out)
    elif kind == "rabbit":
        _rabbit(out)
    elif kind == "zodiac_trio":
        _zodiac_trio(out)
    elif kind == "little_dragon":
        _little_dragon(out)
    elif kind == "mermaid":
        _mermaid(out)
    elif kind == "maliang":
        _maliang(out)
    elif kind == "nine_deer":
        _nine_deer(out)
    elif kind == "zodiac_mouse":
        _zodiac_mouse(out)
    elif kind == "pangu_giant":
        _pangu_giant(out)
    elif kind == "jingwei_bird":
        _jingwei_bird(out)
    elif kind == "little_fox":
        _little_fox(out)
    elif kind == "snowman":
        _snowman(out)
    elif kind == "ocean_girl":
        _ocean_girl(out)
    elif kind == "lion_cub":
        _lion_cub(out)
    elif kind == "red_panda":
        _red_panda(out)
    elif kind == "flying_elephant":
        _flying_elephant(out)
    elif kind == "teacup":
        _teacup(out)
    else:  # bear_pudding / pudding_bear
        _bear(out)

    if label:
        out.extend(_label_pill(label))
    out.append("</g>")
    return out


# ---------------- Renderers ---------------- #

TONE_GRAD = {
    "coral": "url(#fx-toneCoral)",
    "blue": "url(#fx-toneBlue)",
    "amber": "url(#fx-toneAmber)",
    "green": "url(#fx-toneGreen)",
    "purple": "url(#fx-tonePurple)",
    "teal": "url(#fx-toneTeal)",
    "rose": "url(#fx-toneRose)",
    "slate": "url(#fx-toneSlate)",
}


def _tone_fill(name: str | None, default: str) -> str:
    key = name if name in TONES else default
    return TONE_GRAD[key]


def _prop_hearts(px: float, py: float) -> list[str]:
    out = []
    for dx, dy, sc in [(-64, 4, 1.0), (0, -10, 1.2), (64, 4, 0.95)]:
        out.append(
            f'<g transform="translate({_f1(px + dx)},{_f1(py + dy)}) scale({_f1(sc)})">'
            '<path d="M0,4 C-10,-6 -12,-14 -5,-14 C-1,-14 0,-9 0,-9 C0,-9 1,-14 5,-14 C12,-14 10,-6 0,4 Z" '
            'fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.2" stroke-linejoin="round" opacity="0.92"/>'
            '<path d="M-6,-10 Q-4,-12 -2,-11" fill="none" stroke="#FFFFFF" stroke-width="1.4" stroke-linecap="round" opacity="0.7"/>'
            "</g>"
        )
    return out


def _prop_sparkles(px: float, py: float) -> list[str]:
    return [
        f'<circle cx="{_f1(px)}" cy="{_f1(py - 4)}" r="30" fill="url(#fx-glow)" opacity="0.6"/>',
        _sparkle(px - 76, py, 9.5, "url(#fx-gold)", "#D9A22B"),
        _sparkle(px, py - 12, 12.5, "url(#fx-gold)", "#D9A22B"),
        _sparkle(px + 76, py, 9.5, "url(#fx-gold)", "#D9A22B"),
        (
            f'<circle cx="{_f1(px - 44)}" cy="{_f1(py - 14)}" r="2.2" fill="#FFFFFF" opacity="0.9"/>'
            f'<circle cx="{_f1(px + 46)}" cy="{_f1(py - 8)}" r="1.8" fill="#FFFFFF" opacity="0.9"/>'
        ),
    ]


def _prop_bubbles(px: float, py: float) -> list[str]:
    out = []
    for dx, dy, r, g in [
        (-72, 4, 10, "fx-blue"),
        (-8, -12, 13, "fx-rose"),
        (64, -2, 9, "fx-green"),
    ]:
        out.append(
            f'<circle cx="{_f1(px + dx)}" cy="{_f1(py + dy)}" r="{r}" fill="url(#{g})" fill-opacity="0.72" '
            'stroke="#8FB0D8" stroke-width="1.2"/>'
            f'<circle cx="{_f1(px + dx - r * 0.34)}" cy="{_f1(py + dy - r * 0.36)}" r="{_f1(r * 0.28)}" fill="#FFFFFF" opacity="0.85"/>'
        )
    return out


def _prop_flowers(px: float, py: float) -> list[str]:
    petals = ["url(#fx-rose)", "url(#fx-gold)", "url(#fx-purple)"]
    return [
        _flower(px + dx, py + dy, 1.6, petals[i])
        for i, (dx, dy) in enumerate([(-78, 6), (0, -6), (78, 6)])
    ]


def _prop_lotus_lamps(px: float, py: float) -> list[str]:
    out = []
    for dx, dy in [(-78, 8), (0, -4), (78, 8)]:
        out.append(
            f'<g transform="translate({_f1(px + dx)},{_f1(py + dy)})">'
            '<circle cx="0" cy="-4" r="20" fill="url(#fx-glow)" opacity="0.85"/>'
            '<ellipse cx="0" cy="4" rx="16" ry="6" fill="url(#fx-green)" stroke="#5E8C52" stroke-width="1.1"/>'
            '<path d="M-10,2 Q0,-14 10,2 Z" fill="url(#fx-rose)" stroke="#C0708C" stroke-width="1.1"/>'
            '<circle cx="0" cy="-4" r="3.5" fill="url(#fx-gold)" stroke="#D9A22B" stroke-width="0.6"/></g>'
        )
    return out


def render_story_scene(spec: dict, seed: str) -> str:
    width = int(spec.get("width", 1040))
    height = int(spec.get("height", 580))
    title = spec["title"]
    subtitle = spec.get("subtitle", "")
    badge = spec.get("badge", "手绘睡前故事插画")
    backdrop = spec.get("backdrop", "rainbow_forest")
    characters = spec.get("characters", [])[:4]
    bubbles = spec.get("bubbles", [])[:2]
    story_prompt = spec.get("story_prompt", "")
    english_egg = spec.get("english_egg", "")

    rng = _rng(seed, "story_scene")
    out = _svg_header(width, height, seed, title, subtitle, badge)

    # Scene viewport
    sx, sy = 36.0, 88.0
    sw, sh = width - 72.0, 384.0
    layout = spec.get("layout", "stage")

    if layout == "cozy_closeup":
        # Warm storybook spotlight medallion on the left + stacked handwritten dialogue cards on the right
        out.append(
            f'<rect x="{_f1(sx)}" y="{_f1(sy)}" width="{_f1(sw)}" height="{_f1(sh)}" rx="16" '
            f'fill="url(#fx-cardWarm)" stroke="{PAPER_BORDER}" stroke-width="1.6"/>'
        )
        out.append(_tape(sx + 84, sy + 2, -4.0))
        out.append(_tape(sx + sw - 84, sy + 2, 3.5, "url(#fx-cardPink)"))

        # Soft circular storybook vignette on left
        mcx, mcy, mr = sx + 240.0, sy + 192.0, 162.0
        wash = {
            "starlight_bed": "url(#fx-skyDawn)",
            "lantern_festival": "url(#fx-skyLavender)",
            "moon_palace": "url(#fx-skyTwilight)",
            "ocean_palace": "url(#fx-skyOcean)",
            "bamboo_garden": "url(#fx-skyMint)",
            "ancient_sky": "url(#fx-skyDawn)",
        }.get(backdrop, "url(#fx-skyRose)")
        out.append(
            f'<circle cx="{_f1(mcx)}" cy="{_f1(mcy)}" r="{_f1(mr + 10)}" fill="{wash}" opacity="0.45"/>'
            f'<circle cx="{_f1(mcx)}" cy="{_f1(mcy)}" r="{_f1(mr)}" fill="url(#fx-white)" '
            f'stroke="#D4B475" stroke-width="2.2" stroke-dasharray="7,4"/>'
            f'<path d="M{_f1(mcx - 134)},{_f1(mcy + 66)} Q{_f1(mcx)},{_f1(mcy + 40)} '
            f'{_f1(mcx + 134)},{_f1(mcy + 66)} A{_f1(mr)},{_f1(mr)} 0 0,1 {_f1(mcx - 134)},{_f1(mcy + 66)} Z" '
            f'fill="{wash}" opacity="0.72"/>'
        )
        # Cute corner sparkles around the medallion
        for dx, dy, sr in [(-148, -112, 9.0), (144, -104, 8.0), (0, -142, 10.0)]:
            out.append(_sparkle(mcx + dx, mcy + dy, sr))
        # Draw 2 close-up characters standing warm & close inside the medallion
        pair = characters[:2] if len(characters) >= 2 else characters
        if len(pair) == 1:
            out.extend(
                _draw_character(
                    pair[0].get("kind", "xiangxiang"),
                    mcx,
                    mcy + 94,
                    pair[0].get("label", ""),
                )
            )
        elif len(pair) >= 2:
            out.extend(
                _draw_character(
                    pair[0].get("kind", "xiangxiang"),
                    mcx - 68,
                    mcy + 96,
                    pair[0].get("label", ""),
                )
            )
            out.extend(
                _draw_character(
                    pair[1].get("kind", "mom"),
                    mcx + 68,
                    mcy + 96,
                    pair[1].get("label", ""),
                )
            )

        # Stacked dialogue note cards on right side (zero overlap!)
        rx_col = sx + 452.0
        rw_col = sw - 480.0
        cur_card_y = sy + 36.0
        for i, bub in enumerate(bubbles[:2]):
            default_tone = "coral" if i == 0 else "purple"
            tone = _tone(bub.get("tone"), default_tone)
            speaker = bub.get("speaker", "")
            lines = _wrap(bub.get("text", ""), rw_col - 34, 14.5, max_lines=3)
            bh = max(92.0, 34.0 + len(lines) * 23.0 + (22.0 if speaker else 0.0))
            out.extend(
                _sketch_rect(
                    rx_col,
                    cur_card_y,
                    rw_col,
                    bh,
                    fill=_tone_fill(bub.get("tone"), default_tone),
                    stroke=tone["stroke"],
                    rng=_rng(seed, f"closeup_bub_{i}"),
                    rx=16,
                    sw=1.8,
                    shadow=True,
                )
            )
            ty = cur_card_y + 28
            if speaker:
                out.append(
                    f'<text x="{_f1(rx_col + 18)}" y="{_f1(ty)}" font-family="{FONT_HAND}" '
                    f'font-size="14" font-weight="700" fill="{tone["stroke"]}">{escape(speaker)} 说：</text>'
                )
                ty += 24
            for ln in lines:
                out.append(
                    f'<text x="{_f1(rx_col + 18)}" y="{_f1(ty)}" font-family="{FONT_UI}" '
                    f'font-size="14.5" fill="{tone["text"]}">{escape(ln)}</text>'
                )
                ty += 23
            cur_card_y += bh + 28.0

    elif layout == "comic_two_panel":
        # Two side-by-side sketchbook comic panels with a cute hand-drawn transition arrow
        gap = 56.0
        pw = (sw - gap) * 0.5
        p1x, p2x = sx, sx + pw + gap
        panel_tags = ["① 魔法转折", "② 暖心晚安"]
        panel_bgs = ["url(#fx-cardBlue)", "url(#fx-cardWarm)"]
        panel_grounds = ["url(#fx-hill1)", "url(#fx-roseCloth)"]
        panel_strokes = ["#2563EB", "#BE185D"]

        for p_idx, px in enumerate((p1x, p2x)):
            out.extend(
                _sketch_rect(
                    px,
                    sy,
                    pw,
                    sh,
                    fill=panel_bgs[p_idx],
                    stroke=PAPER_BORDER,
                    rng=_rng(seed, f"panel_{p_idx}"),
                    rx=16,
                    sw=1.8,
                    shadow=False,
                )
            )
            # Soft ground hill inside panel
            gy = sy + sh - 74
            out.append(
                f'<path d="M{_f1(px + 3)},{_f1(gy)} Q{_f1(px + pw * 0.5)},{_f1(gy - 18)} '
                f"{_f1(px + pw - 3)},{_f1(gy)} L{_f1(px + pw - 3)},{_f1(sy + sh - 3)} "
                f'L{_f1(px + 3)},{_f1(sy + sh - 3)} Z" fill="{panel_grounds[p_idx]}" '
                f'stroke="{panel_strokes[p_idx]}" stroke-width="1.3" opacity="0.85"/>'
            )
            # Mini panel header pill
            out.append(
                f'<rect x="{_f1(px + 14)}" y="{_f1(sy + 12)}" width="96" height="24" rx="12" '
                f'fill="url(#fx-white)" stroke="{panel_strokes[p_idx]}" stroke-width="1.3"/>'
                f'<text x="{_f1(px + 62)}" y="{_f1(sy + 28.5)}" text-anchor="middle" '
                f'font-family="{FONT_HAND}" font-size="12" font-weight="700" fill="{panel_strokes[p_idx]}">'
                f"{panel_tags[p_idx]}</text>"
            )
            # Speech bubble inside each panel
            if p_idx < len(bubbles):
                bub = bubbles[p_idx]
                default_tone = "blue" if p_idx == 0 else "coral"
                tone = _tone(bub.get("tone"), default_tone)
                bw_in = pw - 32
                lines = _wrap(bub.get("text", ""), bw_in - 26, 13.5, max_lines=3)
                bh_in = max(
                    62.0,
                    26.0 + len(lines) * 20.0 + (18.0 if bub.get("speaker") else 0.0),
                )
                out.extend(
                    _sketch_rect(
                        px + 16,
                        sy + 46,
                        bw_in,
                        bh_in,
                        fill=_tone_fill(bub.get("tone"), default_tone),
                        stroke=tone["stroke"],
                        rng=_rng(seed, f"cbub_{p_idx}"),
                        rx=12,
                        sw=1.5,
                        shadow=True,
                    )
                )
                ty = sy + 68
                if bub.get("speaker"):
                    out.append(
                        f'<text x="{_f1(px + 30)}" y="{_f1(ty)}" font-family="{FONT_HAND}" '
                        f'font-size="13" font-weight="700" fill="{tone["stroke"]}">{escape(bub["speaker"])}</text>'
                    )
                    ty += 20
                for ln in lines:
                    out.append(
                        f'<text x="{_f1(px + 30)}" y="{_f1(ty)}" font-family="{FONT_UI}" '
                        f'font-size="13.5" fill="{tone["text"]}">{escape(ln)}</text>'
                    )
                    ty += 20
            # Characters in panel
            if p_idx == 0:
                p_chars = characters[:2]
            else:
                p_chars = (
                    [characters[0], characters[-1]]
                    if len(characters) >= 2
                    else characters[:1]
                )
            cy_in = sy + sh - 46
            if len(p_chars) == 1:
                out.extend(
                    _draw_character(
                        p_chars[0].get("kind", "xiangxiang"),
                        px + pw * 0.5,
                        cy_in,
                        p_chars[0].get("label", ""),
                    )
                )
            elif len(p_chars) >= 2:
                out.extend(
                    _draw_character(
                        p_chars[0].get("kind", "xiangxiang"),
                        px + pw * 0.3,
                        cy_in,
                        p_chars[0].get("label", ""),
                    )
                )
                out.extend(
                    _draw_character(
                        p_chars[1].get("kind", "mom"),
                        px + pw * 0.72,
                        cy_in,
                        p_chars[1].get("label", ""),
                    )
                )

        # Cute transition arrow between left and right panels
        ax = p1x + pw + 10
        ay = sy + sh * 0.54
        out.append(
            f'<line x1="{_f1(ax)}" y1="{_f1(ay)}" x2="{_f1(ax + 30)}" y2="{_f1(ay)}" '
            f'stroke="#C85A32" stroke-width="3.2" stroke-linecap="round"/>'
            f'<polygon points="{_f1(ax + 26)},{_f1(ay - 8)} {_f1(ax + 40)},{_f1(ay)} {_f1(ax + 26)},{_f1(ay + 8)}" fill="#C85A32"/>'
        )

    else:
        out.extend(_draw_backdrop(backdrop, sx, sy, sw, sh, rng))
        out.append(_tape(sx + 84, sy + 2, -4.0))
        out.append(_tape(sx + sw - 84, sy + 2, 3.5, "url(#fx-cardPink)"))

        # Place 2-4 characters evenly along ground line
        char_y = sy + sh - 52
        n_chars = max(1, len(characters))
        span = sw - 180
        for i, ch in enumerate(characters):
            cx = sx + 90 + (span * 0.5 if n_chars == 1 else span * i / (n_chars - 1))
            out.extend(
                _draw_character(
                    ch.get("kind", "xiangxiang"), cx, char_y, ch.get("label", "")
                )
            )

        # Optional storybook decorative prop in open mid-sky band (single clean motif, zero overlap)
        props_list = spec.get("props", [])
        if props_list:
            prop = props_list[0]
            px_mid = sx + sw * 0.5
            py_mid = sy + 168
            if prop == "hearts":
                out.extend(_prop_hearts(px_mid, py_mid))
            elif prop == "sparkles":
                out.extend(_prop_sparkles(px_mid, py_mid))
            elif prop == "music_notes":
                for dx, dy, col in [
                    (-72, 4, "#6D28D9"),
                    (0, -10, "#2563EB"),
                    (72, 4, "#BE185D"),
                ]:
                    out.append(_mini_doodle("music", px_mid + dx, py_mid + dy, col))
            elif prop == "bubbles":
                out.extend(_prop_bubbles(px_mid, py_mid))
            elif prop == "flowers":
                out.extend(_prop_flowers(px_mid, py_mid))
            elif prop == "lotus_lamps":
                out.extend(_prop_lotus_lamps(px_mid, py_mid))

        # Place 1-2 speech bubbles cleanly in upper scene zone (non-overlapping)
        bubble_slots = [(sx + 28, sy + 22), (sx + sw - 348, sy + 22)]
        for i, bub in enumerate(bubbles[:2]):
            bx, by = bubble_slots[i]
            bw = 320.0
            default_tone = "amber" if i == 0 else "blue"
            tone = _tone(bub.get("tone"), default_tone)
            text = bub.get("text", "")
            speaker = bub.get("speaker", "")
            lines = _wrap(text, bw - 30, 13.5, max_lines=3)
            bh = max(62.0, 26.0 + len(lines) * 20.0 + (18.0 if speaker else 0.0))
            out.extend(
                _sketch_rect(
                    bx,
                    by,
                    bw,
                    bh,
                    fill=_tone_fill(bub.get("tone"), default_tone),
                    stroke=tone["stroke"],
                    rng=_rng(seed, f"bub_{i}"),
                    rx=14,
                    sw=1.7,
                    shadow=True,
                )
            )
            cur_y = by + 22
            if speaker:
                out.append(
                    f'<text x="{_f1(bx + 15)}" y="{_f1(cur_y)}" font-family="{FONT_HAND}" '
                    f'font-size="13" font-weight="700" fill="{tone["stroke"]}">{escape(speaker)}</text>'
                )
                cur_y += 20
            for ln in lines:
                out.append(
                    f'<text x="{_f1(bx + 15)}" y="{_f1(cur_y)}" font-family="{FONT_UI}" '
                    f'font-size="13.5" fill="{tone["text"]}">{escape(ln)}</text>'
                )
                cur_y += 20

    # Bottom interactive strip (story prompt + bilingual egg)
    foot_y = sy + sh + 16
    left_w = sw * 0.60 - 8
    right_w = sw * 0.40 - 8
    out.extend(
        _sketch_rect(
            sx,
            foot_y,
            left_w,
            66,
            fill="url(#fx-cardWarm)",
            stroke="#B45309",
            rng=_rng(seed, "prompt_box"),
            rx=12,
            sw=1.5,
            shadow=False,
        )
    )
    out.append(
        f'<text x="{_f1(sx + 16)}" y="{_f1(foot_y + 24)}" font-family="{FONT_HAND}" '
        f'font-size="13.5" font-weight="700" fill="#78350F">互动小提问（讲故事时停下来问想想）</text>'
    )
    p_lines = _wrap(story_prompt, left_w - 32, 13.0, max_lines=2)
    for idx, ln in enumerate(p_lines):
        out.append(
            f'<text x="{_f1(sx + 16)}" y="{_f1(foot_y + 44 + idx * 17)}" font-family="{FONT_UI}" '
            f'font-size="13" fill="#451A03">{escape(ln)}</text>'
        )

    rx_box = sx + left_w + 16
    out.extend(
        _sketch_rect(
            rx_box,
            foot_y,
            right_w,
            66,
            fill="url(#fx-cardBlue)",
            stroke="#2563EB",
            rng=_rng(seed, "egg_box"),
            rx=12,
            sw=1.5,
            shadow=False,
        )
    )
    out.append(
        f'<text x="{_f1(rx_box + 16)}" y="{_f1(foot_y + 24)}" font-family="{FONT_HAND}" '
        f'font-size="13.5" font-weight="700" fill="#1E3A8A">双语故事小彩蛋</text>'
    )
    e_lines = _wrap(english_egg, right_w - 32, 13.0, max_lines=2)
    for idx, ln in enumerate(e_lines):
        out.append(
            f'<text x="{_f1(rx_box + 16)}" y="{_f1(foot_y + 44 + idx * 17)}" font-family="{FONT_UI}" '
            f'font-size="13" fill="#1E3A8A">{escape(ln)}</text>'
        )

    out.append("</svg>")
    return "\n".join(out) + "\n"


def _mini_doodle(icon: str, cx: float, cy: float, stroke: str) -> str:
    if icon == "star":
        return (
            f'<polygon points="{_star_points(cx, cy, 13, 6)}" fill="url(#fx-gold)" '
            f'stroke="{stroke}" stroke-width="1.4" stroke-linejoin="round"/>'
        )
    if icon == "book":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<rect x="-13" y="-10" width="13" height="20" rx="2" fill="url(#fx-white)" stroke="{stroke}" stroke-width="1.4"/>'
            f'<rect x="0" y="-10" width="13" height="20" rx="2" fill="url(#fx-cream)" stroke="{stroke}" stroke-width="1.4"/>'
            f'<path d="M-10,-5 H-3 M-10,-1 H-3 M3,-5 H10 M3,-1 H10" stroke="{stroke}" stroke-width="1" opacity="0.45" stroke-linecap="round"/>'
            f"</g>"
        )
    if icon == "ball":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<circle r="12" fill="url(#fx-blue)" stroke="{stroke}" stroke-width="1.5"/>'
            f'<path d="M-10,-5 Q0,4 10,-5 M-8,8 Q0,-2 8,8" fill="none" stroke="#FFFFFF" stroke-width="1.3" opacity="0.75"/>'
            f'<circle cx="-4" cy="-5" r="2.4" fill="#FFFFFF" opacity="0.7"/>'
            f"</g>"
        )
    if icon == "music":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})" stroke="{stroke}" stroke-width="1.8" fill="none">'
            f'<path d="M-4,8 L-4,-8 L10,-11 L10,5"/>'
            f'<circle cx="-7" cy="8" r="3.5" fill="url(#fx-purple)" stroke="{stroke}" stroke-width="1.4"/>'
            f'<circle cx="7" cy="5" r="3.5" fill="url(#fx-purple)" stroke="{stroke}" stroke-width="1.4"/>'
            f"</g>"
        )
    if icon == "clock":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<circle r="12" fill="url(#fx-white)" stroke="{stroke}" stroke-width="1.5"/>'
            f'<circle cx="-4" cy="-4" r="3" fill="#FFFFFF" opacity="0.75"/>'
            f'<line x1="0" y1="0" x2="0" y2="-7" stroke="{stroke}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="6" y2="2" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round"/>'
            f"</g>"
        )
    return (
        f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
        f'<circle r="11" fill="url(#fx-white)" stroke="{stroke}" stroke-width="1.5" stroke-dasharray="4,2"/>'
        f'<circle r="4.5" fill="url(#fx-gold)" stroke="{stroke}" stroke-width="1"/>'
        f"</g>"
    )


def render_activity_cards(spec: dict, seed: str) -> str:
    width = int(spec.get("width", 1040))
    height = int(spec.get("height", 540))
    title = spec["title"]
    subtitle = spec.get("subtitle", "")
    badge = spec.get("badge", "周末亲子游戏卡")
    cards = spec.get("cards", [])[:3]
    pocket_phrase = spec.get("pocket_phrase", "")

    out = _svg_header(width, height, seed, title, subtitle, badge)

    margin = 36.0
    gap = 22.0
    n = max(1, len(cards))
    card_w = (width - 2 * margin - gap * (n - 1)) / n
    card_y = 96.0
    card_h = 340.0

    default_tones = ["coral", "blue", "green"]
    default_icons = ["star", "book", "ball"]

    for idx, card in enumerate(cards):
        cx = margin + idx * (card_w + gap)
        default_tone = default_tones[idx % len(default_tones)]
        tone = _tone(card.get("tone"), default_tone)
        crng = _rng(seed, f"card_{idx}")
        out.extend(
            _sketch_rect(
                cx,
                card_y,
                card_w,
                card_h,
                fill=_tone_fill(card.get("tone"), default_tone),
                stroke=tone["stroke"],
                rng=crng,
                rx=16,
                sw=1.9,
                shadow=True,
            )
        )
        out.append(_tape(cx + card_w * 0.5, card_y + 1, (-3.5, 2.5, -2.0)[idx % 3]))
        out.append(
            _mini_doodle(
                card.get("icon", default_icons[idx % 3]),
                cx + 32,
                card_y + 42,
                tone["stroke"],
            )
        )

        # Age badge
        age_tag = card.get("age", "3–6 岁")
        aw = max(56, _text_w(age_tag, 11.5) + 18)
        out.append(
            f'<rect x="{_f1(cx + card_w - aw - 16)}" y="{_f1(card_y + 26)}" width="{_f1(aw)}" height="24" '
            f'rx="12" fill="url(#fx-white)" stroke="{tone["stroke"]}" stroke-width="1.3"/>'
        )
        out.append(
            f'<text x="{_f1(cx + card_w - aw / 2 - 16)}" y="{_f1(card_y + 42)}" text-anchor="middle" '
            f'font-family="{FONT_UI}" font-size="11.5" font-weight="700" fill="{tone["stroke"]}">{escape(age_tag)}</text>'
        )

        # Card title
        ctitle = card.get("title", f"游戏 {idx + 1}")
        t_lines = _wrap(ctitle, card_w - 32, 16.5, max_lines=2)
        ty = card_y + 82
        for ln in t_lines:
            out.append(
                f'<text x="{_f1(cx + 18)}" y="{_f1(ty)}" font-family="{FONT_HAND}" '
                f'font-size="16.5" font-weight="700" fill="{tone["text"]}">{escape(ln)}</text>'
            )
            ty += 22

        # Divider
        out.append(
            f'<line x1="{_f1(cx + 18)}" y1="{_f1(ty - 6)}" x2="{_f1(cx + card_w - 18)}" y2="{_f1(ty - 6)}" '
            f'stroke="{tone["stroke"]}" stroke-width="1.1" stroke-dasharray="4,3" opacity="0.5"/>'
        )
        ty += 14

        # Props
        props = card.get("props", "")
        if props:
            p_lines = _wrap(f"道具：{props}", card_w - 34, 12.8, max_lines=2)
            for ln in p_lines:
                out.append(
                    f'<text x="{_f1(cx + 18)}" y="{_f1(ty)}" font-family="{FONT_UI}" '
                    f'font-size="12.8" font-weight="600" fill="{tone["stroke"]}">{escape(ln)}</text>'
                )
                ty += 19
            ty += 6

        # Play steps
        play = card.get("play", "")
        play_lines = _wrap(play, card_w - 34, 13.0, max_lines=5)
        for ln in play_lines:
            out.append(
                f'<text x="{_f1(cx + 18)}" y="{_f1(ty)}" font-family="{FONT_UI}" '
                f'font-size="13" fill="{INK}">{escape(ln)}</text>'
            )
            ty += 19.5

        # Bottom relay bar inside card
        relay = card.get("relay", "")
        if relay:
            ry = card_y + card_h - 48
            out.append(
                f'<rect x="{_f1(cx + 14)}" y="{_f1(ry)}" width="{_f1(card_w - 28)}" height="34" '
                f'rx="9" fill="url(#fx-white)" fill-opacity="0.9" stroke="{tone["stroke"]}" stroke-width="1.2"/>'
            )
            r_lines = _wrap(relay, card_w - 44, 11.8, max_lines=1)
            out.append(
                f'<text x="{_f1(cx + 24)}" y="{_f1(ry + 21)}" font-family="{FONT_UI}" '
                f'font-size="11.8" font-weight="600" fill="{tone["text"]}">{escape(r_lines[0])}</text>'
            )

    # Bottom bilingual pocket bar
    bar_y = card_y + card_h + 22
    out.extend(
        _sketch_rect(
            margin,
            bar_y,
            width - 2 * margin,
            56,
            fill="url(#fx-cardWarm)",
            stroke="#B45309",
            rng=_rng(seed, "pocket"),
            rx=14,
            sw=1.6,
            shadow=False,
        )
    )
    out.append(
        f'<text x="{_f1(margin + 18)}" y="{_f1(bar_y + 23)}" font-family="{FONT_HAND}" '
        f'font-size="13.5" font-weight="700" fill="#78350F">玩的时候随口说（亲子英语小口袋）</text>'
    )
    pp = _wrap(pocket_phrase, width - 2 * margin - 36, 13.0, max_lines=1)
    if pp:
        out.append(
            f'<text x="{_f1(margin + 18)}" y="{_f1(bar_y + 44)}" font-family="{FONT_UI}" '
            f'font-size="13" fill="#451A03">{escape(pp[0])}</text>'
        )

    out.append("</svg>")
    return "\n".join(out) + "\n"


def render_storybook_svg(spec: dict, seed: str) -> str:
    kind = spec.get("type")
    if kind == "story_scene":
        return render_story_scene(spec, seed)
    if kind == "activity_cards":
        return render_activity_cards(spec, seed)
    raise ValueError(f"unsupported storybook figure type: {kind!r}")


def lint_svg(svg_text: str) -> list[str]:
    """Validate XML well-formedness, viewBox, warm paper background, safety, and text bounds."""
    errors: list[str] = []
    if "<foreignObject" in svg_text or "<script" in svg_text:
        errors.append("E-UNSAFE: forbidden <foreignObject> or <script> found")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return [f"E-XML: {exc}"]

    vb = root.attrib.get("viewBox", "")
    parts = vb.split()
    if len(parts) != 4:
        errors.append("E-VIEWBOX: missing or invalid viewBox")
        return errors
    _, _, vw, vh = (float(p) for p in parts)
    if PAPER_BG not in svg_text:
        errors.append("E-BG: missing warm paper background rect")

    # Collect absolute <text> bounding boxes (ignoring transformed group labels that stay within character)
    boxes: list[tuple[float, float, float, float, str]] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag != "text":
            continue
        txt = "".join(elem.itertext()).strip()
        if not txt:
            continue
        x = float(elem.attrib.get("x", "0"))
        y = float(elem.attrib.get("y", "0"))
        fs = float(elem.attrib.get("font-size", "13"))
        anchor = elem.attrib.get("text-anchor", "start")
        # Skip small local-coordinate character labels inside translated groups
        if x == 0.0 and abs(y) < 35.0:
            continue
        tw = _text_w(txt, fs)
        if anchor == "middle":
            x1, x2 = x - tw / 2, x + tw / 2
        elif anchor == "end":
            x1, x2 = x - tw, x
        else:
            x1, x2 = x, x + tw
        y1, y2 = y - fs * 0.85, y + fs * 0.2
        if x1 < 8 or x2 > vw - 8 or y1 < 6 or y2 > vh - 6:
            errors.append(
                f"E-CLIP: text {txt!r} exceeds canvas bounds ({x1:.1f}..{x2:.1f}, {y1:.1f}..{y2:.1f})"
            )
        boxes.append((x1, y1, x2, y2, txt))

    for i in range(len(boxes)):
        ax1, ay1, ax2, ay2, at = boxes[i]
        for j in range(i + 1, len(boxes)):
            bx1, by1, bx2, by2, bt = boxes[j]
            if ax1 < bx2 - 2 and ax2 > bx1 + 2 and ay1 < by2 - 2 and ay2 > by1 + 2:
                errors.append(f"E-OVERLAP: {at!r} overlaps {bt!r}")
    return errors
