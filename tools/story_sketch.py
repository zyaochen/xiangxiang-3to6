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
SHADOW_COLOR = "#E4DEC9"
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


def _wobble_line(
    x1: float, y1: float, x2: float, y2: float, rng: random.Random, amp: float = 1.4
) -> str:
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return f"M{_f1(x1)},{_f1(y1)}"
    steps = max(2, int(dist / 26))
    nx, ny = -dy / dist, dx / dist
    pts = []
    for i in range(steps + 1):
        t = i / steps
        jitter = 0.0 if i in (0, steps) else rng.uniform(-amp, amp)
        px = x1 + dx * t + nx * jitter
        py = y1 + dy * t + ny * jitter
        pts.append((px, py))
    d = [f"M{_f1(pts[0][0])},{_f1(pts[0][1])}"]
    for i in range(1, len(pts)):
        mx = (pts[i - 1][0] + pts[i][0]) * 0.5
        my = (pts[i - 1][1] + pts[i][1]) * 0.5
        d.append(f"Q{_f1(pts[i - 1][0])},{_f1(pts[i - 1][1])} {_f1(mx)},{_f1(my)}")
    d.append(f"L{_f1(pts[-1][0])},{_f1(pts[-1][1])}")
    return " ".join(d)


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
    out: list[str] = []
    if shadow:
        out.append(
            f'<rect x="{_f1(x + 3.5)}" y="{_f1(y + 4.0)}" width="{_f1(w)}" height="{_f1(h)}" '
            f'rx="{_f1(rx)}" fill="{SHADOW_COLOR}" opacity="0.72"/>'
        )
    out.append(
        f'<rect x="{_f1(x)}" y="{_f1(y)}" width="{_f1(w)}" height="{_f1(h)}" '
        f'rx="{_f1(rx)}" fill="{fill}" stroke="none"/>'
    )
    dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
    for pass_idx in range(2):
        amp = 1.1 if pass_idx == 0 else 1.5
        op = "0.95" if pass_idx == 0 else "0.52"
        pw = sw if pass_idx == 0 else sw * 0.72
        ox = rng.uniform(-0.8, 0.8)
        oy = rng.uniform(-0.8, 0.8)
        segs = [
            _wobble_line(x + rx + ox, y + oy, x + w - rx + ox, y + oy, rng, amp),
            _wobble_line(
                x + w + ox, y + rx + oy, x + w + ox, y + h - rx + oy, rng, amp
            ),
            _wobble_line(
                x + w - rx + ox, y + h + oy, x + rx + ox, y + h + oy, rng, amp
            ),
            _wobble_line(x + ox, y + h - rx + oy, x + ox, y + rx + oy, rng, amp),
        ]
        for seg in segs:
            out.append(
                f'<path d="{seg}" fill="none" stroke="{stroke}" stroke-width="{_f1(pw)}" '
                f'stroke-linecap="round" opacity="{op}"{dash_attr}/>'
            )
    return out


def _tape(cx: float, cy: float, angle: float, color: str = "#FEF3C7") -> str:
    return (
        f'<g transform="translate({_f1(cx)},{_f1(cy)}) rotate({_f1(angle)})">'
        f'<rect x="-34" y="-9" width="68" height="18" rx="3" fill="{color}" '
        f'stroke="#D4B475" stroke-width="1.0" opacity="0.86"/>'
        f"</g>"
    )


def _star_points(cx: float, cy: float, r_out: float, r_in: float) -> str:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append(f"{_f1(cx + r * math.cos(ang))},{_f1(cy + r * math.sin(ang))}")
    return " ".join(pts)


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
        (
            '<linearGradient id="bgSkyDay" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#DCEFFF"/>'
            '<stop offset="65%" stop-color="#F0F9FF"/>'
            '<stop offset="100%" stop-color="#FEFCE8"/></linearGradient>'
        ),
        (
            '<linearGradient id="bgSkySnow" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#DBEAFE"/>'
            '<stop offset="60%" stop-color="#EFF6FF"/>'
            '<stop offset="100%" stop-color="#FFFFFF"/></linearGradient>'
        ),
        (
            '<linearGradient id="bgSkySunset" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#FDBA74"/>'
            '<stop offset="55%" stop-color="#FED7AA"/>'
            '<stop offset="100%" stop-color="#FEF3C7"/></linearGradient>'
        ),
        (
            '<linearGradient id="bgSkyLantern" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#C7D2FE"/>'
            '<stop offset="55%" stop-color="#E0E7FF"/>'
            '<stop offset="100%" stop-color="#FCE7F3"/></linearGradient>'
        ),
        (
            '<linearGradient id="bgMeadow" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#BBF7D0"/>'
            '<stop offset="100%" stop-color="#86EFAC"/></linearGradient>'
        ),
        (
            '<radialGradient id="sunGlow" cx="50%" cy="50%" r="50%">'
            '<stop offset="0%" stop-color="#FEF08A"/>'
            '<stop offset="65%" stop-color="#FDE047" stop-opacity="0.72"/>'
            '<stop offset="100%" stop-color="#FDE047" stop-opacity="0"/></radialGradient>'
        ),
        (
            '<radialGradient id="skinGrad" cx="42%" cy="35%" r="62%">'
            '<stop offset="0%" stop-color="#FFF7ED"/>'
            '<stop offset="100%" stop-color="#FDE2C8"/></radialGradient>'
        ),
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
                fill="#FCEAE3",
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


# ---------------- Hand-drawn Storybook Backdrops ---------------- #


def _draw_backdrop(
    kind: str, x: float, y: float, w: float, h: float, rng: random.Random
) -> list[str]:
    out: list[str] = []
    # Base clipped canvas frame inside the sketchbook page
    out.append(
        f'<rect x="{_f1(x)}" y="{_f1(y)}" width="{_f1(w)}" height="{_f1(h)}" rx="16" '
        f'fill="#FFFDF8" stroke="{PAPER_BORDER}" stroke-width="1.6"/>'
    )
    ground_y = y + h - 78

    if kind == "snow_castle":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="url(#bgSkySnow)"/>'
        )
        # Distant snow peaks for depth
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} L{_f1(x + w * 0.24)},{_f1(ground_y - 78)} '
            f"L{_f1(x + w * 0.46)},{_f1(ground_y - 22)} L{_f1(x + w * 0.72)},{_f1(ground_y - 88)} "
            f'L{_f1(x + w - 2)},{_f1(ground_y - 16)} L{_f1(x + w - 2)},{_f1(ground_y + 20)} L{_f1(x + 2)},{_f1(ground_y + 20)} Z" '
            'fill="#DBEAFE" opacity="0.65"/>'
        )
        # Aurora ribbon
        out.append(
            f'<path d="M{_f1(x + 24)},{_f1(y + 52)} Q{_f1(x + w * 0.3)},{_f1(y + 18)} '
            f'{_f1(x + w * 0.55)},{_f1(y + 56)} T{_f1(x + w - 24)},{_f1(y + 40)}" '
            f'fill="none" stroke="#93C5FD" stroke-width="14" stroke-linecap="round" opacity="0.45"/>'
        )
        # Snow hills
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 6)} Q{_f1(x + w * 0.28)},{_f1(ground_y - 26)} '
            f"{_f1(x + w * 0.56)},{_f1(ground_y)} T{_f1(x + w - 2)},{_f1(ground_y - 8)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.4" stroke-dasharray="5,3"/>'
        )
        # Hand-drawn castle silhouette in background center-left
        cx = x + 98
        cy = ground_y - 122
        out.append(
            f'<g opacity="0.92">'
            f'<rect x="{_f1(cx)}" y="{_f1(cy + 42)}" width="96" height="80" rx="4" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.8"/>'
            f'<rect x="{_f1(cx - 28)}" y="{_f1(cy + 58)}" width="30" height="64" rx="3" fill="#E0E7FF" stroke="#2563EB" stroke-width="1.6"/>'
            f'<rect x="{_f1(cx + 94)}" y="{_f1(cy + 58)}" width="30" height="64" rx="3" fill="#E0E7FF" stroke="#2563EB" stroke-width="1.6"/>'
            f'<polygon points="{_f1(cx + 10)},{_f1(cy + 42)} {_f1(cx + 48)},{_f1(cy - 8)} {_f1(cx + 86)},{_f1(cy + 42)}" fill="#93C5FD" stroke="#2563EB" stroke-width="1.8"/>'
            f'<polygon points="{_f1(cx - 32)},{_f1(cy + 58)} {_f1(cx - 13)},{_f1(cy + 26)} {_f1(cx + 6)},{_f1(cy + 58)}" fill="#A5B4FC" stroke="#2563EB" stroke-width="1.6"/>'
            f'<polygon points="{_f1(cx + 90)},{_f1(cy + 58)} {_f1(cx + 109)},{_f1(cy + 26)} {_f1(cx + 128)},{_f1(cy + 58)}" fill="#A5B4FC" stroke="#2563EB" stroke-width="1.6"/>'
            f'<rect x="{_f1(cx + 35)}" y="{_f1(cy + 84)}" width="26" height="38" rx="13" fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>'
            f"</g>"
        )
        # Snowflakes
        for i in range(9):
            sx = x + 60 + i * (w - 120) / 8 + rng.uniform(-16, 16)
            sy = y + 30 + (i % 3) * 32 + rng.uniform(-6, 6)
            r = 6 + (i % 2) * 3
            out.append(
                f'<g transform="translate({_f1(sx)},{_f1(sy)})" stroke="#60A5FA" stroke-width="1.4" stroke-linecap="round">'
                f'<line x1="-{r}" y1="0" x2="{r}" y2="0"/>'
                f'<line x1="0" y1="-{r}" x2="0" y2="{r}"/>'
                f'<line x1="-{_f1(r * 0.7)}" y1="-{_f1(r * 0.7)}" x2="{_f1(r * 0.7)}" y2="{_f1(r * 0.7)}"/>'
                f'<line x1="-{_f1(r * 0.7)}" y1="{_f1(r * 0.7)}" x2="{_f1(r * 0.7)}" y2="-{_f1(r * 0.7)}"/>'
                f"</g>"
            )

    elif kind == "lotus_pond":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 90)}" '
            f'rx="14" fill="#FFF7ED"/>'
        )
        # Warm sun
        out.append(
            f'<circle cx="{_f1(x + w - 95)}" cy="{_f1(y + 62)}" r="28" fill="#FDE68A" stroke="#D97706" stroke-width="1.8" stroke-dasharray="5,3"/>'
        )
        # Pond water
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 10)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 32)} '
            f'{_f1(x + w - 2)},{_f1(ground_y - 10)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#CCFBF1" stroke="#0F766E" stroke-width="1.5"/>'
        )
        # Lotus pads & pink blooms
        for px, py, sc in [
            (x + 120, ground_y + 26, 1.0),
            (x + 260, ground_y + 42, 0.85),
            (x + w - 160, ground_y + 30, 1.1),
        ]:
            out.append(
                f'<g transform="translate({_f1(px)},{_f1(py)}) scale({_f1(sc)})">'
                f'<ellipse cx="0" cy="8" rx="34" ry="12" fill="#86EFAC" stroke="#15803D" stroke-width="1.5"/>'
                f'<path d="M-16,4 Q-12,-14 0,-18 Q12,-14 16,4 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.4"/>'
                f'<path d="M-24,6 Q-14,-8 -4,4 M24,6 Q14,-8 4,4" fill="#FCE7F3" stroke="#BE185D" stroke-width="1.3"/>'
                f"</g>"
            )

    elif kind == "cloud_mountain":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#F0F9FF"/>'
        )
        # Distant mountain peaks
        out.append(
            f'<path d="M{_f1(x + 12)},{_f1(ground_y + 10)} L{_f1(x + 150)},{_f1(y + 84)} '
            f"L{_f1(x + 280)},{_f1(ground_y + 10)} L{_f1(x + 420)},{_f1(y + 98)} "
            f'L{_f1(x + 560)},{_f1(ground_y + 10)} Z" fill="#DCFCE7" stroke="#15803D" stroke-width="1.6" opacity="0.72"/>'
        )
        # Rainbow arc
        for idx, col in enumerate(
            ["#F87171", "#FBBF24", "#34D399", "#60A5FA", "#A78BFA"]
        ):
            rr = 230 - idx * 9
            out.append(
                f'<path d="M{_f1(x + w * 0.5 - rr)},{_f1(ground_y + 12)} '
                f'A{rr},{rr - 65} 0 0,1 {_f1(x + w * 0.5 + rr)},{_f1(ground_y + 12)}" '
                f'fill="none" stroke="{col}" stroke-width="5" opacity="0.52"/>'
            )
        # Fluffy cloud floor
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 8)} Q{_f1(x + 90)},{_f1(ground_y - 26)} '
            f"{_f1(x + 190)},{_f1(ground_y + 2)} Q{_f1(x + 310)},{_f1(ground_y - 24)} "
            f"{_f1(x + 450)},{_f1(ground_y + 4)} Q{_f1(x + 610)},{_f1(ground_y - 22)} "
            f"{_f1(x + 760)},{_f1(ground_y + 2)} Q{_f1(x + 880)},{_f1(ground_y - 18)} "
            f"{_f1(x + w - 2)},{_f1(ground_y + 6)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1.8"/>'
        )

    elif kind == "moon_palace":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 4)}" '
            f'rx="14" fill="#EEF2FF"/>'
        )
        # Soft twilight dome
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 86)}" '
            f'rx="14" fill="#1E293B" opacity="0.88"/>'
        )
        # Big glowing crescent moon centered in open sky between bubbles
        mx, my = x + w * 0.5 - 10, y + 66
        out.append(
            f'<path d="M{_f1(mx)},{_f1(my - 36)} A40,40 0 1,0 {_f1(mx + 44)},{_f1(my + 26)} '
            f'A31,31 0 1,1 {_f1(mx)},{_f1(my - 36)} Z" fill="#FDE68A" stroke="#F59E0B" stroke-width="1.8"/>'
        )
        # Twinkling stars
        for i in range(14):
            sx = x + 65 + i * (w - 130) / 13
            sy = y + 32 + (i * 37) % 110
            sr = 4 + (i % 3) * 2.2
            out.append(
                f'<polygon points="{_star_points(sx, sy, sr, sr * 0.44)}" fill="#FEF08A" opacity="0.9"/>'
            )
        # Starlight cloud meadow
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 4)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 26)} '
            f'{_f1(x + w - 2)},{_f1(ground_y - 4)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#EDE9FE" stroke="#7C3AED" stroke-width="1.6"/>'
        )

    elif kind == "ocean_palace":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 4)}" '
            f'rx="14" fill="#E0F2FE"/>'
        )
        # Underwater light rays
        for rx_pos in [x + 160, x + 460, x + 760]:
            out.append(
                f'<polygon points="{_f1(rx_pos)},{_f1(y + 4)} {_f1(rx_pos + 70)},{_f1(y + 4)} '
                f'{_f1(rx_pos + 120)},{_f1(ground_y)} {_f1(rx_pos - 20)},{_f1(ground_y)}" '
                f'fill="#FFFFFF" opacity="0.35"/>'
            )
        # Sandy seafloor + coral
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.35)},{_f1(ground_y - 18)} '
            f"{_f1(x + w * 0.7)},{_f1(ground_y + 6)} T{_f1(x + w - 2)},{_f1(ground_y - 6)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#FEF3C7" stroke="#D97706" stroke-width="1.5"/>'
        )
        # Floating bubbles
        for i in range(10):
            bx = x + 70 + i * (w - 140) / 9
            by = y + 36 + (i * 29) % 130
            br = 5 + (i % 3) * 3
            out.append(
                f'<circle cx="{_f1(bx)}" cy="{_f1(by)}" r="{br}" fill="#FFFFFF" '
                f'fill-opacity="0.55" stroke="#0284C7" stroke-width="1.2"/>'
            )

    elif kind == "cozy_tent":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FFFBEB"/>'
        )
        # Fairy string lights along top
        out.append(
            f'<path d="M{_f1(x + 18)},{_f1(y + 26)} Q{_f1(x + w * 0.5)},{_f1(y + 64)} '
            f'{_f1(x + w - 18)},{_f1(y + 26)}" fill="none" stroke="#92400E" stroke-width="1.5"/>'
        )
        for i in range(9):
            t = (i + 1) / 10
            lx = x + 18 + t * (w - 36)
            ly = y + 26 + 4 * t * (1 - t) * 28
            col = ["#FBBF24", "#F472B6", "#60A5FA", "#34D399"][i % 4]
            out.append(
                f'<circle cx="{_f1(lx)}" cy="{_f1(ly + 5)}" r="5.5" fill="{col}" stroke="{INK}" stroke-width="1"/>'
            )
        # Warm wooden floor & rug
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="#FDE68A" opacity="0.55"/>'
        )
        # Play tent on left
        tx = x + 76
        ty = ground_y - 120
        out.append(
            f'<polygon points="{_f1(tx)},{_f1(ty + 124)} {_f1(tx + 72)},{_f1(ty)} {_f1(tx + 144)},{_f1(ty + 124)}" '
            f'fill="#FCE7F3" stroke="#BE185D" stroke-width="2.0"/>'
            f'<polygon points="{_f1(tx + 46)},{_f1(ty + 124)} {_f1(tx + 72)},{_f1(ty + 48)} {_f1(tx + 98)},{_f1(ty + 124)}" '
            f'fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>'
        )

    elif kind == "animal_town":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#EFF6FF"/>'
        )
        # Pastel town rooftops
        houses = [
            (x + 56, 76, 86, "#FCE7F3", "#BE185D"),
            (x + 144, 68, 102, "#FEF3C7", "#B45309"),
            (x + w - 210, 74, 96, "#DCFCE7", "#15803D"),
            (x + w - 122, 66, 84, "#EDE9FE", "#6D28D9"),
        ]
        for hx, hw, hh, hfill, hst in houses:
            hy = ground_y - hh + 8
            out.append(
                f'<rect x="{_f1(hx)}" y="{_f1(hy)}" width="{hw}" height="{hh}" rx="5" '
                f'fill="{hfill}" stroke="{hst}" stroke-width="1.6"/>'
                f'<polygon points="{_f1(hx - 6)},{_f1(hy)} {_f1(hx + hw / 2)},{_f1(hy - 26)} '
                f'{_f1(hx + hw + 6)},{_f1(hy)}" fill="{hfill}" stroke="{hst}" stroke-width="1.6"/>'
            )
        # Cobblestone lane
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="#F1F5F9" stroke="#64748B" stroke-width="1.4"/>'
        )

    elif kind == "zodiac_market":
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FFF7ED"/>'
        )
        # Red festival lanterns along top
        for i in range(6):
            lx = x + 90 + i * (w - 180) / 5
            ly = y + 34 + (i % 2) * 8
            out.append(
                f'<line x1="{_f1(lx)}" y1="{_f1(y + 4)}" x2="{_f1(lx)}" y2="{_f1(ly)}" stroke="#B45309" stroke-width="1.4"/>'
                f'<ellipse cx="{_f1(lx)}" cy="{_f1(ly + 14)}" rx="14" ry="11" fill="#FCA5A5" stroke="#DC2626" stroke-width="1.6"/>'
                f'<line x1="{_f1(lx)}" y1="{_f1(ly + 25)}" x2="{_f1(lx)}" y2="{_f1(ly + 34)}" stroke="#F59E0B" stroke-width="2"/>'
            )
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="#FEF3C7" stroke="#B45309" stroke-width="1.4"/>'
        )

    elif kind == "starlight_bed":
        # Warm twilight bedroom with starry window, moon glow & cozy cloud quilt
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FFF7ED"/>'
        )
        # Centered starry bedroom window (sits cleanly between top-left & top-right speech bubbles!)
        wx, wy = x + w * 0.5 - 64, y + 22
        out.append(
            f'<rect x="{_f1(wx)}" y="{_f1(wy)}" width="128" height="110" rx="12" fill="#1E293B" stroke="#B45309" stroke-width="2.2"/>'
            f'<line x1="{_f1(wx + 64)}" y1="{_f1(wy)}" x2="{_f1(wx + 64)}" y2="{_f1(wy + 110)}" stroke="#B45309" stroke-width="1.8"/>'
            f'<line x1="{_f1(wx)}" y1="{_f1(wy + 55)}" x2="{_f1(wx + 128)}" y2="{_f1(wy + 55)}" stroke="#B45309" stroke-width="1.8"/>'
            f'<circle cx="{_f1(wx + 32)}" cy="{_f1(wy + 30)}" r="12" fill="#FDE68A"/>'
            f'<polygon points="{_star_points(wx + 94, wy + 28, 7, 3)}" fill="#FEF08A"/>'
            f'<polygon points="{_star_points(wx + 88, wy + 80, 5.5, 2.4)}" fill="#FEF08A"/>'
        )
        # Glowing warm bedside nightlamp on right
        out.append(
            f'<circle cx="{_f1(x + w - 92)}" cy="{_f1(ground_y - 38)}" r="26" fill="#FDE68A" opacity="0.45"/>'
            f'<circle cx="{_f1(x + w - 92)}" cy="{_f1(ground_y - 38)}" r="14" fill="#FBBF24" stroke="#B45309" stroke-width="1.6"/>'
            f'<rect x="{_f1(x + w - 98)}" y="{_f1(ground_y - 24)}" width="12" height="22" rx="3" fill="#B45309"/>'
        )
        # Soft patchwork quilt ground
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 18)} '
            f'{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#FCE7F3" stroke="#BE185D" stroke-width="1.6" stroke-dasharray="6,4"/>'
        )

    elif kind == "lantern_festival":
        # Festive twilight sky with glowing gold/crimson lanterns & crescent moon
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#312E81" opacity="0.86"/>'
        )
        # Warm glowing full moon in center open sky
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 66)}" r="28" fill="#FEF08A" stroke="#F59E0B" stroke-width="2"/>'
        )
        # Festive curved lantern garland
        for i in range(5):
            lx = x + 150 + i * (w - 300) / 4
            ly = y + 116 + abs(i - 2) * 8
            col = "#FCA5A5" if i % 2 == 0 else "#FDE68A"
            st = "#DC2626" if i % 2 == 0 else "#D97706"
            out.append(
                f'<ellipse cx="{_f1(lx)}" cy="{_f1(ly)}" rx="15" ry="12" fill="{col}" stroke="{st}" stroke-width="1.6"/>'
                f'<line x1="{_f1(lx)}" y1="{_f1(ly + 12)}" x2="{_f1(lx)}" y2="{_f1(ly + 24)}" stroke="#FBBF24" stroke-width="2"/>'
            )
        # Warm stone courtyard floor
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>'
        )

    elif kind == "ancient_sky":
        # Mythic pastel dawn sky with golden sunbeams & five-color clouds
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FFFBEB"/>'
        )
        # Radiant dawn sun in open center
        scx, scy = x + w * 0.5, y + 84
        out.append(
            f'<circle cx="{_f1(scx)}" cy="{_f1(scy)}" r="30" fill="#FDE68A" stroke="#D97706" stroke-width="1.8"/>'
        )
        for ang_deg in range(0, 360, 45):
            rad = math.radians(ang_deg)
            out.append(
                f'<line x1="{_f1(scx + 36 * math.cos(rad))}" y1="{_f1(scy + 36 * math.sin(rad))}" '
                f'x2="{_f1(scx + 48 * math.cos(rad))}" y2="{_f1(scy + 48 * math.sin(rad))}" '
                f'stroke="#F59E0B" stroke-width="2" stroke-linecap="round"/>'
            )
        # Five-color mythic stones / clouds floating mid-sky
        for idx, col in enumerate(
            ["#FCA5A5", "#FDE68A", "#86EFAC", "#93C5FD", "#DDD6FE"]
        ):
            fx = x + 130 + idx * (w - 260) / 4
            fy = ground_y - 98 + (idx % 2) * 18
            out.append(
                f'<ellipse cx="{_f1(fx)}" cy="{_f1(fy)}" rx="24" ry="11" fill="{col}" opacity="0.72"/>'
            )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.35)},{_f1(ground_y - 22)} '
            f"{_f1(x + w * 0.68)},{_f1(ground_y)} Q{_f1(x + w * 0.85)},{_f1(ground_y + 10)} "
            f"{_f1(x + w - 2)},{_f1(ground_y - 6)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#DCFCE7" stroke="#0F766E" stroke-width="1.6"/>'
        )

    elif kind == "bamboo_garden":
        # Serene bamboo grove & blossom garden
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#F0FDF4"/>'
        )
        # Bamboo stalks on left & right edges
        for bx in (x + 56, x + 84, x + w - 84, x + w - 56):
            out.append(
                f'<line x1="{_f1(bx)}" y1="{_f1(y + 18)}" x2="{_f1(bx)}" y2="{_f1(ground_y + 8)}" '
                f'stroke="#15803D" stroke-width="6" stroke-linecap="round" opacity="0.65"/>'
                f'<line x1="{_f1(bx - 5)}" y1="{_f1(y + 92)}" x2="{_f1(bx + 5)}" y2="{_f1(y + 92)}" stroke="#14532D" stroke-width="2"/>'
                f'<line x1="{_f1(bx - 5)}" y1="{_f1(y + 168)}" x2="{_f1(bx + 5)}" y2="{_f1(y + 168)}" stroke="#14532D" stroke-width="2"/>'
            )
        # Floating pink peach blossoms
        for i in range(6):
            px = x + 150 + i * (w - 300) / 5
            py = y + 48 + (i % 3) * 28
            out.append(
                f'<circle cx="{_f1(px)}" cy="{_f1(py)}" r="5.5" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.1"/>'
            )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 20)} '
            f'{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#BBF7D0" stroke="#15803D" stroke-width="1.6"/>'
        )

    elif kind == "magic_kitchen":
        # Sunny warm kitchen / tea-party dining table backdrop
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FFFBEB"/>'
        )
        # Checkered bunting banner in open middle sky
        for i in range(7):
            bx = x + w * 0.5 - 105 + i * 35
            col = ["#FDE68A", "#FBCFE8", "#BAE6FD", "#BBF7D0"][i % 4]
            out.append(
                f'<polygon points="{_f1(bx)},{_f1(y + 22)} {_f1(bx + 26)},{_f1(y + 22)} {_f1(bx + 13)},{_f1(y + 44)}" '
                f'fill="{col}" stroke="#B45309" stroke-width="1.2"/>'
            )
        # Warm wooden dining floor & tablecloth strip
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 4)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y + 2)}" '
            f'rx="12" fill="#FEF3C7" stroke="#D97706" stroke-width="1.6"/>'
        )

    elif kind == "tropical_island":
        # Turquoise ocean bay, golden sandbar & gentle coconut palm
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#E0F2FE"/>'
        )
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 62)}" r="26" fill="#FDE047" stroke="#F59E0B" stroke-width="1.8"/>'
        )
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 34)}" width="{_f1(w - 4)}" height="40" fill="#7DD3FC" opacity="0.72"/>'
        )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 2)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 20)} '
            f"{_f1(x + w - 2)},{_f1(ground_y + 2)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="#FEF3C7" stroke="#D97706" stroke-width="1.6"/>'
        )

    elif kind == "rose_castle":
        # Romantic fairytale library & rose garden courtyard
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#FDF2F8"/>'
        )
        # Tall arched golden storybook window
        wx = x + w * 0.5
        out.append(
            f'<path d="M{_f1(wx - 48)},{_f1(ground_y)} L{_f1(wx - 48)},{_f1(y + 72)} '
            f'A48,48 0 0,1 {_f1(wx + 48)},{_f1(y + 72)} L{_f1(wx + 48)},{_f1(ground_y)} Z" '
            f'fill="#FEF9C3" stroke="#D97706" stroke-width="1.8" opacity="0.8"/>'
        )
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(ground_y - 2)}" width="{_f1(w - 4)}" height="{_f1(y + h - ground_y)}" '
            f'rx="12" fill="#FCE7F3" stroke="#BE185D" stroke-width="1.6"/>'
        )

    elif kind == "savanna_sunset":
        # Warm golden-apricot savanna twilight sky & rolling acacia hill
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="url(#bgSkySunset)"/>'
        )
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(ground_y - 42)}" r="72" fill="url(#sunGlow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(ground_y - 42)}" r="42" fill="#FDE68A" stroke="#F59E0B" stroke-width="1.8" opacity="0.9"/>'
        )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 26)} '
            f"{_f1(x + w - 2)},{_f1(ground_y + 4)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="#FED7AA" stroke="#C2410C" stroke-width="1.6"/>'
        )

    elif kind == "lantern_sky":
        # Dreamy lavender-indigo sky dotted with floating golden wish lanterns
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="url(#bgSkyLantern)"/>'
        )
        for lx, ly in [
            (w * 0.36, 62),
            (w * 0.5, 42),
            (w * 0.64, 68),
            (w * 0.44, 108),
            (w * 0.57, 112),
        ]:
            out.append(
                f'<circle cx="{_f1(x + lx)}" cy="{_f1(y + ly)}" r="22" fill="url(#sunGlow)" opacity="0.65"/>'
                f'<rect x="{_f1(x + lx - 10)}" y="{_f1(y + ly - 14)}" width="20" height="26" rx="6" '
                f'fill="#FDE68A" stroke="#D97706" stroke-width="1.4"/>'
                f'<circle cx="{_f1(x + lx)}" cy="{_f1(y + ly + 4)}" r="4" fill="#F59E0B"/>'
            )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 16)} '
            f"{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.6"/>'
        )

    else:  # rainbow_forest or park_meadow (warm sunny green meadow + layered hills + clouds + magic tree)
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="url(#bgSkyDay)"/>'
        )
        # Soft glowing sun + fluffy clouds
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 56)}" r="46" fill="url(#sunGlow)"/>'
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 56)}" r="22" fill="#FDE047" stroke="#F59E0B" stroke-width="1.8"/>'
            f'<g opacity="0.88"><path d="M{_f1(x + w * 0.30)},{_f1(y + 62)} Q{_f1(x + w * 0.30 - 12)},{_f1(y + 62)} {_f1(x + w * 0.30 - 12)},{_f1(y + 53)} '
            f"Q{_f1(x + w * 0.30 - 12)},{_f1(y + 44)} {_f1(x + w * 0.30)},{_f1(y + 44)} Q{_f1(x + w * 0.30 + 6)},{_f1(y + 34)} {_f1(x + w * 0.30 + 20)},{_f1(y + 36)} "
            f'Q{_f1(x + w * 0.30 + 34)},{_f1(y + 38)} {_f1(x + w * 0.30 + 36)},{_f1(y + 48)} Q{_f1(x + w * 0.30 + 46)},{_f1(y + 50)} {_f1(x + w * 0.30 + 42)},{_f1(y + 62)} Z" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/></g>'
            f'<g opacity="0.86"><path d="M{_f1(x + w * 0.66)},{_f1(y + 72)} Q{_f1(x + w * 0.66 - 10)},{_f1(y + 72)} {_f1(x + w * 0.66 - 10)},{_f1(y + 64)} '
            f"Q{_f1(x + w * 0.66 - 10)},{_f1(y + 56)} {_f1(x + w * 0.66 + 2)},{_f1(y + 56)} Q{_f1(x + w * 0.66 + 8)},{_f1(y + 47)} {_f1(x + w * 0.66 + 20)},{_f1(y + 49)} "
            f'Q{_f1(x + w * 0.66 + 32)},{_f1(y + 52)} {_f1(x + w * 0.66 + 34)},{_f1(y + 62)} Q{_f1(x + w * 0.66 + 42)},{_f1(y + 64)} {_f1(x + w * 0.66 + 38)},{_f1(y + 72)} Z" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2"/></g>'
        )
        # Distant pastel hills behind meadow
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y - 6)} Q{_f1(x + w * 0.22)},{_f1(ground_y - 66)} '
            f"{_f1(x + w * 0.48)},{_f1(ground_y - 14)} Q{_f1(x + w * 0.76)},{_f1(ground_y - 72)} "
            f'{_f1(x + w - 2)},{_f1(ground_y - 18)} L{_f1(x + w - 2)},{_f1(ground_y + 20)} L{_f1(x + 2)},{_f1(ground_y + 20)} Z" '
            'fill="#D1FAE5" opacity="0.72"/>'
        )
        # Rainbow arc if rainbow_forest
        if kind == "rainbow_forest":
            for idx, col in enumerate(
                ["#F87171", "#FBBF24", "#34D399", "#60A5FA", "#A78BFA"]
            ):
                rr = 208 - idx * 8
                out.append(
                    f'<path d="M{_f1(x + w * 0.5 - rr)},{_f1(ground_y + 10)} '
                    f'A{rr},{rr - 55} 0 0,1 {_f1(x + w * 0.5 + rr)},{_f1(ground_y + 10)}" '
                    f'fill="none" stroke="{col}" stroke-width="5" opacity="0.48"/>'
                )
        # Layered meadow hills
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.25)},{_f1(ground_y - 24)} '
            f"{_f1(x + w * 0.55)},{_f1(ground_y + 2)} T{_f1(x + w - 2)},{_f1(ground_y - 10)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="url(#bgMeadow)" stroke="#15803D" stroke-width="1.6"/>'
        )
        # Big storybook tree on left + smaller bush on right
        tx, ty = x + 102, ground_y - 24
        out.append(
            f'<rect x="{_f1(tx - 10)}" y="{_f1(ty - 48)}" width="20" height="62" rx="6" fill="#B45309" stroke="#78350F" stroke-width="1.6"/>'
            f'<circle cx="{_f1(tx)}" cy="{_f1(ty - 72)}" r="40" fill="#4ADE80" stroke="#15803D" stroke-width="1.8"/>'
            f'<circle cx="{_f1(tx - 26)}" cy="{_f1(ty - 58)}" r="26" fill="#86EFAC" stroke="#15803D" stroke-width="1.5"/>'
            f'<circle cx="{_f1(tx + 28)}" cy="{_f1(ty - 58)}" r="26" fill="#86EFAC" stroke="#15803D" stroke-width="1.5"/>'
            f'<circle cx="{_f1(tx - 12)}" cy="{_f1(ty - 82)}" r="6" fill="#FEF08A" opacity="0.75"/>'
            f'<circle cx="{_f1(tx + 14)}" cy="{_f1(ty - 64)}" r="5" fill="#F472B6" opacity="0.8"/>'
        )
        bx = x + w - 72
        out.append(
            f'<circle cx="{_f1(bx)}" cy="{_f1(ground_y - 8)}" r="22" fill="#86EFAC" stroke="#15803D" stroke-width="1.4" opacity="0.85"/>'
            f'<circle cx="{_f1(bx - 18)}" cy="{_f1(ground_y - 2)}" r="15" fill="#BBF7D0" stroke="#15803D" stroke-width="1.3" opacity="0.85"/>'
        )

    # Universal gentle foreground storybook sparkles / tiny flowers along bottom corners
    is_night = kind in (
        "moon_palace",
        "starlight_bed",
        "lantern_festival",
        "lantern_sky",
        "ancient_sky",
    )
    is_snow = kind == "snow_castle"
    for idx in range(6):
        fx = x + 36 + idx * (w - 72) / 5 + rng.uniform(-10, 10)
        fy = y + h - 18 - (idx % 2) * 14 + rng.uniform(-3, 3)
        if is_night:
            out.append(
                f'<circle cx="{_f1(fx)}" cy="{_f1(fy - 140)}" r="2.2" fill="#FEF08A" opacity="0.78"/>'
            )
        elif is_snow:
            out.append(
                f'<circle cx="{_f1(fx)}" cy="{_f1(fy)}" r="3.2" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1" opacity="0.85"/>'
            )
        else:
            col = ["#F472B6", "#FDE047", "#FB7185", "#A78BFA", "#FBBF24", "#60A5FA"][
                idx
            ]
            out.append(
                f'<g transform="translate({_f1(fx)},{_f1(fy)})" opacity="0.85">'
                f'<circle cx="-3" cy="0" r="2.6" fill="{col}"/><circle cx="3" cy="0" r="2.6" fill="{col}"/>'
                f'<circle cx="0" cy="-3" r="2.6" fill="{col}"/><circle cx="0" cy="3" r="2.6" fill="{col}"/>'
                f'<circle cx="0" cy="0" r="2" fill="#FEF08A"/></g>'
            )

    return out


# ---------------- Hand-drawn Cute Storybook Characters ---------------- #


def _cute_face(
    cy: float,
    spread: float = 7.2,
    mouth_stroke: str = "#BE185D",
    blush: str = "#FDA4AF",
) -> list[str]:
    """Sparkling storybook eyes with twin white highlights, soft oval blush, and warm smile."""
    return [
        f'<circle cx="{_f1(-spread)}" cy="{_f1(cy - 1.5)}" r="3.1" fill="#2B2D42"/>',
        f'<circle cx="{_f1(-spread - 1.0)}" cy="{_f1(cy - 2.6)}" r="1.15" fill="#FFFFFF"/>',
        f'<circle cx="{_f1(-spread + 1.0)}" cy="{_f1(cy - 0.5)}" r="0.6" fill="#FFFFFF"/>',
        f'<circle cx="{_f1(spread)}" cy="{_f1(cy - 1.5)}" r="3.1" fill="#2B2D42"/>',
        f'<circle cx="{_f1(spread - 1.0)}" cy="{_f1(cy - 2.6)}" r="1.15" fill="#FFFFFF"/>',
        f'<circle cx="{_f1(spread + 1.0)}" cy="{_f1(cy - 0.5)}" r="0.6" fill="#FFFFFF"/>',
        f'<ellipse cx="{_f1(-spread - 5.2)}" cy="{_f1(cy + 3.2)}" rx="4.0" ry="2.3" fill="{blush}" opacity="0.68"/>',
        f'<ellipse cx="{_f1(spread + 5.2)}" cy="{_f1(cy + 3.2)}" rx="4.0" ry="2.3" fill="{blush}" opacity="0.68"/>',
        f'<path d="M-4.8,{_f1(cy + 5.0)} Q0,{_f1(cy + 10.0)} 4.8,{_f1(cy + 5.0)}" fill="none" stroke="{mouth_stroke}" stroke-width="1.8" stroke-linecap="round"/>',
    ]


def _draw_character(kind: str, cx: float, cy: float, label: str = "") -> list[str]:
    """Draw a rich Q-version watercolor-storybook character centered at cx, standing at cy."""
    out: list[str] = [f'<g transform="translate({_f1(cx)},{_f1(cy)})">']
    # Soft warm ground shadow
    out.append(
        '<ellipse cx="0" cy="5" rx="34" ry="8.5" fill="#94A3B8" opacity="0.32"/>'
    )

    if kind == "xiangxiang":
        # Q-version Xiangxiang: twin buns with pink bows, bangs, layered star dress, shoes & wand
        out.extend(
            [
                '<rect x="-12" y="-7" width="8" height="10" rx="4" fill="#9A3412"/>',
                '<rect x="4" y="-7" width="8" height="10" rx="4" fill="#9A3412"/>',
                # Back hair volume
                '<ellipse cx="0" cy="-64" rx="24" ry="22" fill="#3B2F2F"/>',
                # Layered ruffled pink dress
                '<path d="M-19,-44 Q0,-48 19,-44 L31,-4 Q0,3 -31,-4 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="2" stroke-linejoin="round"/>',
                '<path d="M-14,-43 L14,-43 L19,-18 Q0,-14 -19,-18 Z" fill="#FCE7F3"/>',
                '<path d="M-9,-44 Q0,-37 9,-44" fill="#FFFFFF" stroke="#BE185D" stroke-width="1.4"/>',
                '<polygon points="'
                + _star_points(0, -25, 8.5, 3.8)
                + '" fill="#FDE047" stroke="#B45309" stroke-width="1.2"/>',
                # Cute arms
                '<path d="M-18,-38 Q-31,-30 -27,-20" fill="none" stroke="#FDBA74" stroke-width="6.5" stroke-linecap="round"/>',
                '<path d="M18,-38 Q30,-42 33,-48" fill="none" stroke="#FDBA74" stroke-width="6.5" stroke-linecap="round"/>',
                # Twin buns & bows
                '<circle cx="-21" cy="-82" r="10" fill="#3B2F2F" stroke="#1E1B1B" stroke-width="1.4"/>',
                '<circle cx="21" cy="-82" r="10" fill="#3B2F2F" stroke="#1E1B1B" stroke-width="1.4"/>',
                '<circle cx="-18" cy="-74" r="4" fill="#F472B6" stroke="#BE185D" stroke-width="1.1"/>',
                '<circle cx="18" cy="-74" r="4" fill="#F472B6" stroke="#BE185D" stroke-width="1.1"/>',
                # Head & bangs
                '<circle cx="0" cy="-65" r="22" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-70 Q-12,-90 0,-88 Q13,-90 21,-70 Q10,-77 0,-72 Q-10,-77 -21,-70 Z" fill="#3B2F2F"/>',
                *_cute_face(-63, 7.5, "#BE185D"),
                # Magic star wand
                '<line x1="32" y1="-48" x2="49" y2="-70" stroke="#B45309" stroke-width="2.6" stroke-linecap="round"/>',
                '<polygon points="'
                + _star_points(51, -74, 11.5, 5.2)
                + '" fill="#FDE047" stroke="#B45309" stroke-width="1.4" stroke-linejoin="round"/>',
            ]
        )
    elif kind == "snow_princess":
        out.extend(
            [
                # Flowing ice cape behind
                '<path d="M-24,-46 Q-44,-22 -40,-2 Q0,8 40,-2 Q44,-22 24,-46 Z" fill="#BAE6FD" opacity="0.68" stroke="#38BDF8" stroke-width="1.5"/>',
                # Braided golden hair behind
                '<path d="M-14,-62 Q-26,-42 -20,-18" fill="none" stroke="#FBBF24" stroke-width="9" stroke-linecap="round"/>',
                '<path d="M-14,-62 Q-26,-42 -20,-18" fill="none" stroke="#B45309" stroke-width="1.5" stroke-dasharray="4,4"/>',
                # Layered snow gown
                '<path d="M-17,-48 Q0,-51 17,-48 L32,-2 Q0,5 -32,-2 Z" fill="#DBEAFE" stroke="#2563EB" stroke-width="2" stroke-linejoin="round"/>',
                '<path d="M-11,-46 L11,-46 L17,-8 Q0,-4 -17,-8 Z" fill="#EFF6FF"/>',
                # Arms
                '<path d="M-17,-41 Q-27,-34 -24,-24" fill="none" stroke="#FDBA74" stroke-width="5.8" stroke-linecap="round"/>',
                '<path d="M17,-41 Q28,-42 32,-47" fill="none" stroke="#FDBA74" stroke-width="5.8" stroke-linecap="round"/>',
                # Head, golden bangs & tiara
                '<circle cx="0" cy="-70" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-74 Q-8,-96 0,-93 Q10,-96 21,-74 Q8,-81 0,-76 Q-9,-81 -21,-74 Z" fill="#FDE047" stroke="#B45309" stroke-width="1.4"/>',
                '<polygon points="-11,-89 -13,-102 -4,-94 0,-105 4,-94 13,-102 11,-89" fill="#FBBF24" stroke="#B45309" stroke-width="1.4" stroke-linejoin="round"/>',
                '<circle cx="0" cy="-94" r="2.2" fill="#38BDF8"/>',
                *_cute_face(-68, 7.2, "#2563EB"),
                # Magic snowflake orb
                '<circle cx="35" cy="-50" r="11" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.6" stroke-dasharray="3,2"/>',
                '<path d="M35,-56 L35,-44 M29,-50 L41,-50 M31,-54 L39,-46 M31,-46 L39,-54" stroke="#0284C7" stroke-width="1.4" stroke-linecap="round"/>',
            ]
        )
    elif kind == "nezha":
        out.extend(
            [
                # Flowing Hun-Tian-Ling crimson silk ribbon
                '<path d="M-42,-48 Q-18,-86 0,-54 Q20,-24 44,-60" fill="none" stroke="#EF4444" stroke-width="6" stroke-linecap="round" opacity="0.8"/>',
                # Glowing Wind-Fire Wheels under shoes
                '<circle cx="-16" cy="-4" r="12" fill="#FEF08A" stroke="#DC2626" stroke-width="2.4" stroke-dasharray="5,3"/>',
                '<circle cx="16" cy="-4" r="12" fill="#FEF08A" stroke="#DC2626" stroke-width="2.4" stroke-dasharray="5,3"/>',
                '<circle cx="-16" cy="-4" r="4" fill="#F97316"/><circle cx="16" cy="-4" r="4" fill="#F97316"/>',
                # Lotus tunic + golden Qiankun hoop
                '<path d="M-19,-46 Q0,-49 19,-46 L25,-14 Q0,-10 -25,-14 Z" fill="#FEE2E2" stroke="#DC2626" stroke-width="2"/>',
                '<polygon points="-13,-43 13,-43 0,-21" fill="#EF4444" stroke="#991B1B" stroke-width="1.4"/>',
                '<path d="M-18,-38 Q-30,-44 -34,-50" fill="none" stroke="#FDBA74" stroke-width="6" stroke-linecap="round"/>',
                '<path d="M18,-38 Q30,-44 34,-50" fill="none" stroke="#FDBA74" stroke-width="6" stroke-linecap="round"/>',
                '<circle cx="36" cy="-54" r="8" fill="none" stroke="#F59E0B" stroke-width="3"/>',
                # Head & double buns with crimson ties
                '<circle cx="-19" cy="-85" r="9.5" fill="#2B2D42"/>',
                '<circle cx="19" cy="-85" r="9.5" fill="#2B2D42"/>',
                '<path d="M-26,-84 L-12,-84 M12,-84 L26,-84" stroke="#EF4444" stroke-width="3" stroke-linecap="round"/>',
                '<circle cx="0" cy="-68" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-20,-74 Q-10,-92 0,-89 Q10,-92 20,-74 Q8,-80 0,-75 Q-8,-80 -20,-74 Z" fill="#2B2D42"/>',
                '<circle cx="0" cy="-75" r="2.2" fill="#EF4444"/>',
                *_cute_face(-66, 7.2, "#DC2626"),
            ]
        )
    elif kind == "wukong":
        out.extend(
            [
                # Fluffy glowing Somersault Cloud
                '<ellipse cx="0" cy="-3" rx="36" ry="11" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<circle cx="-19" cy="-8" r="10" fill="#FFFFFF" stroke="#60A5FA" stroke-width="1.6"/>',
                '<circle cx="19" cy="-8" r="10" fill="#FFFFFF" stroke="#60A5FA" stroke-width="1.6"/>',
                '<circle cx="0" cy="-10" r="11" fill="#FFFFFF"/>',
                # Golden tunic & tiger-stripe skirt
                '<rect x="-18" y="-48" width="36" height="34" rx="10" fill="#FEF08A" stroke="#B45309" stroke-width="2"/>',
                '<rect x="-19" y="-26" width="38" height="13" rx="5" fill="#FDBA74" stroke="#9A3412" stroke-width="1.6"/>',
                '<path d="M-10,-25 L-8,-14 M0,-25 L2,-14 M10,-25 L8,-14" stroke="#7C2D12" stroke-width="2"/>',
                '<path d="M-18,-38 Q-28,-32 -25,-22" fill="none" stroke="#FDE68A" stroke-width="6" stroke-linecap="round"/>',
                '<path d="M18,-38 Q26,-42 29,-48" fill="none" stroke="#FDE68A" stroke-width="6" stroke-linecap="round"/>',
                # Monkey head, peach face mask & golden fillet
                '<circle cx="-22" cy="-68" r="7" fill="#F59E0B" stroke="#92400E" stroke-width="1.6"/>',
                '<circle cx="22" cy="-68" r="7" fill="#F59E0B" stroke="#92400E" stroke-width="1.6"/>',
                '<circle cx="0" cy="-68" r="21" fill="#F59E0B" stroke="#92400E" stroke-width="1.9"/>',
                '<path d="M-16,-68 Q-12,-80 0,-74 Q12,-80 16,-68 Q18,-50 0,-49 Q-18,-50 -16,-68 Z" fill="#FFF7ED"/>',
                '<path d="M-19,-81 Q0,-89 19,-81" fill="none" stroke="#FDE047" stroke-width="4.5" stroke-linecap="round"/>',
                '<circle cx="0" cy="-85" r="3" fill="#EF4444"/>',
                *_cute_face(-66, 7.0, "#92400E"),
                # Ruyi Jingu Bang golden staff
                '<line x1="25" y1="-88" x2="38" y2="-10" stroke="#EF4444" stroke-width="5.2" stroke-linecap="round"/>',
                '<line x1="25" y1="-88" x2="27" y2="-74" stroke="#FDE047" stroke-width="5.4" stroke-linecap="round"/>',
                '<line x1="36" y1="-22" x2="38" y2="-10" stroke="#FDE047" stroke-width="5.4" stroke-linecap="round"/>',
            ]
        )
    elif kind == "nuwa":
        out.extend(
            [
                '<path d="M-40,-44 Q0,-82 40,-44" fill="none" stroke="#2DD4BF" stroke-width="5.5" stroke-linecap="round" opacity="0.82"/>',
                '<path d="M-22,-46 Q0,-49 22,-46 L32,-2 Q0,4 -32,-2 Z" fill="#CCFBF1" stroke="#0F766E" stroke-width="2"/>',
                '<path d="M-12,-46 L12,-46 L16,-2 L-16,-2 Z" fill="#F0FDFA"/>',
                '<circle cx="0" cy="-91" r="9.5" fill="#2B2D42"/>',
                '<circle cx="0" cy="-88" r="3.5" fill="#FDE047"/>',
                '<circle cx="0" cy="-68" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-72 Q-10,-91 0,-88 Q10,-91 21,-72 Q8,-79 0,-74 Q-8,-79 -21,-72 Z" fill="#2B2D42"/>',
                *_cute_face(-66, 7.0, "#0F766E"),
                '<circle cx="32" cy="-58" r="6" fill="#F87171" stroke="#991B1B" stroke-width="1.2"/>',
                '<circle cx="43" cy="-46" r="6" fill="#FBBF24" stroke="#B45309" stroke-width="1.2"/>',
                '<circle cx="33" cy="-34" r="6" fill="#34D399" stroke="#15803D" stroke-width="1.2"/>',
                '<circle cx="44" cy="-23" r="5.5" fill="#60A5FA" stroke="#1E3A8A" stroke-width="1.2"/>',
                '<circle cx="34" cy="-13" r="5.5" fill="#C084FC" stroke="#6D28D9" stroke-width="1.2"/>',
            ]
        )
    elif kind == "mulan":
        out.extend(
            [
                '<path d="M-30,-46 Q-40,-18 -26,-2 L26,-2 Q40,-18 30,-46 Z" fill="#FCA5A5" stroke="#B91C1C" stroke-width="2"/>',
                '<rect x="-15" y="-46" width="30" height="42" rx="7" fill="#FEF3C7" stroke="#92400E" stroke-width="1.8"/>',
                '<line x1="-15" y1="-26" x2="15" y2="-26" stroke="#B91C1C" stroke-width="4"/>',
                '<path d="M8,-88 Q28,-96 32,-68" fill="none" stroke="#2B2D42" stroke-width="7.5" stroke-linecap="round"/>',
                '<circle cx="0" cy="-68" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-72 Q-10,-91 0,-88 Q10,-91 21,-72 Q8,-79 0,-74 Q-8,-79 -21,-72 Z" fill="#2B2D42"/>',
                *_cute_face(-66, 7.2, "#B91C1C"),
            ]
        )
    elif kind == "change":
        out.extend(
            [
                '<path d="M-40,-56 Q0,-22 40,-56" fill="none" stroke="#C4B5FD" stroke-width="5.5" stroke-linecap="round" opacity="0.88"/>',
                '<path d="M-20,-46 Q0,-49 20,-46 L33,-2 Q0,4 -33,-2 Z" fill="#EDE9FE" stroke="#6D28D9" stroke-width="2"/>',
                '<path d="M-11,-46 L11,-46 L15,-2 L-15,-2 Z" fill="#F5F3FF"/>',
                '<circle cx="0" cy="-91" r="9" fill="#2B2D42"/>',
                '<circle cx="0" cy="-68" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-72 Q-10,-91 0,-88 Q10,-91 21,-72 Q8,-79 0,-74 Q-8,-79 -21,-72 Z" fill="#2B2D42"/>',
                *_cute_face(-66, 7.0, "#6D28D9"),
                # Cute Jade Rabbit beside
                '<ellipse cx="35" cy="-14" rx="13" ry="11" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.6"/>',
                '<ellipse cx="31" cy="-31" rx="3.8" ry="10" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.4"/>',
                '<ellipse cx="39" cy="-31" rx="3.8" ry="10" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.4"/>',
                '<ellipse cx="31" cy="-31" rx="1.6" ry="6" fill="#FBCFE8"/><ellipse cx="39" cy="-31" rx="1.6" ry="6" fill="#FBCFE8"/>',
                '<circle cx="32" cy="-15" r="1.5" fill="#BE185D"/><circle cx="38" cy="-15" r="1.5" fill="#BE185D"/>',
            ]
        )
    elif kind == "rabbit_detective":
        out.extend(
            [
                '<rect x="-12" y="-7" width="8" height="9" rx="4" fill="#1E3A8A"/>',
                '<rect x="4" y="-7" width="8" height="9" rx="4" fill="#1E3A8A"/>',
                '<rect x="-19" y="-45" width="38" height="40" rx="13" fill="#93C5FD" stroke="#1D4ED8" stroke-width="2"/>',
                '<rect x="-19" y="-22" width="38" height="6" fill="#1E3A8A"/>',
                '<circle cx="0" cy="-19" r="3.5" fill="#FDE047"/>',
                '<ellipse cx="-10" cy="-96" rx="6.5" ry="18" fill="#FFFFFF" stroke="#334155" stroke-width="1.8" transform="rotate(-6 -10 -96)"/>',
                '<ellipse cx="10" cy="-96" rx="6.5" ry="18" fill="#FFFFFF" stroke="#334155" stroke-width="1.8" transform="rotate(6 10 -96)"/>',
                '<ellipse cx="-10" cy="-96" rx="3" ry="12" fill="#FBCFE8" transform="rotate(-6 -10 -96)"/>',
                '<ellipse cx="10" cy="-96" rx="3" ry="12" fill="#FBCFE8" transform="rotate(6 10 -96)"/>',
                '<circle cx="0" cy="-64" r="21" fill="#FFFFFF" stroke="#334155" stroke-width="1.9"/>',
                *_cute_face(-64, 7.2, "#EC4899"),
                '<polygon points="-3.2,-60 3.2,-60 0,-56.5" fill="#EC4899"/>',
                '<line x1="22" y1="-26" x2="14" y2="-18" stroke="#78350F" stroke-width="3.6" stroke-linecap="round"/>',
                '<circle cx="31" cy="-35" r="10.5" fill="#FEF3C7" stroke="#B45309" stroke-width="2.2"/>',
                '<path d="M27,-39 Q31,-42 35,-38" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round"/>',
            ]
        )
    elif kind == "little_dragon":
        out.extend(
            [
                # Cute dragon wings behind
                '<path d="M-24,-34 Q-46,-54 -38,-22 Q-28,-18 -20,-24 Z" fill="#86EFAC" stroke="#15803D" stroke-width="1.6"/>',
                '<path d="M24,-34 Q46,-54 38,-22 Q28,-18 20,-24 Z" fill="#86EFAC" stroke="#15803D" stroke-width="1.6"/>',
                '<ellipse cx="0" cy="-28" rx="27" ry="26" fill="#4ADE80" stroke="#15803D" stroke-width="2"/>',
                '<ellipse cx="0" cy="-23" rx="16" ry="16" fill="#FEF3C7"/>',
                '<path d="M-10,-28 L10,-28 M-11,-21 L11,-21 M-9,-14 L9,-14" stroke="#F59E0B" stroke-width="1.4" opacity="0.6"/>',
                '<polygon points="-14,-82 -8,-95 -3,-80" fill="#FDE047" stroke="#B45309" stroke-width="1.5"/>',
                '<polygon points="14,-82 8,-95 3,-80" fill="#FDE047" stroke="#B45309" stroke-width="1.5"/>',
                '<circle cx="0" cy="-64" r="21" fill="#86EFAC" stroke="#15803D" stroke-width="2"/>',
                *_cute_face(-64, 7.5, "#14532D"),
                '<circle cx="31" cy="-66" r="7.5" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.4" opacity="0.88"/>',
                '<circle cx="45" cy="-77" r="9.5" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.4" opacity="0.88"/>',
            ]
        )
    elif kind == "mermaid":
        out.extend(
            [
                '<path d="M-16,-44 L16,-44 L14,-14 Q28,-2 38,-14 Q26,6 0,0 Q-20,0 -16,-44 Z" fill="#5EEAD4" stroke="#0F766E" stroke-width="2"/>',
                '<path d="M-24,-70 Q-30,-38 -20,-24 M24,-70 Q30,-38 20,-24" fill="none" stroke="#EA580C" stroke-width="7.5" stroke-linecap="round"/>',
                '<circle cx="0" cy="-66" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-70 Q-8,-90 0,-87 Q10,-90 21,-70 Q8,-77 0,-72 Q-8,-77 -21,-70 Z" fill="#EA580C"/>',
                '<circle cx="15" cy="-80" r="5" fill="#F472B6" stroke="#BE185D" stroke-width="1.2"/>',
                *_cute_face(-64, 7.0, "#BE185D"),
                '<rect x="22" y="-44" width="22" height="18" rx="4" fill="#FEF08A" stroke="#B45309" stroke-width="1.6"/>',
            ]
        )
    elif kind == "maliang":
        out.extend(
            [
                '<path d="M-19,-46 Q0,-49 19,-46 L23,-2 L-23,-2 Z" fill="#C7D2FE" stroke="#4338CA" stroke-width="2"/>',
                '<line x1="-19" y1="-22" x2="19" y2="-22" stroke="#4338CA" stroke-width="4"/>',
                '<circle cx="0" cy="-91" r="8" fill="#2B2D42"/>',
                '<circle cx="0" cy="-68" r="20.5" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-20,-72 Q-10,-90 0,-87 Q10,-90 20,-72 Q8,-78 0,-73 Q-8,-78 -20,-72 Z" fill="#2B2D42"/>',
                *_cute_face(-66, 7.0, "#4338CA"),
                '<line x1="20" y1="-26" x2="47" y2="-78" stroke="#92400E" stroke-width="4.8" stroke-linecap="round"/>',
                '<polygon points="44,-75 56,-91 53,-71" fill="#F59E0B" stroke="#B45309" stroke-width="1.4"/>',
            ]
        )
    elif kind == "mom_dad":
        out.extend(
            [
                '<path d="M-38,-48 L-8,-48 L-4,-2 L-42,-2 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.8"/>',
                '<circle cx="-23" cy="-68" r="16.5" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.7"/>',
                '<path d="M-39,-72 Q-23,-90 -7,-72" fill="#3B2F2F"/>',
                '<circle cx="-28" cy="-68" r="2.2" fill="#2B2D42"/><circle cx="-18" cy="-68" r="2.2" fill="#2B2D42"/>',
                '<path d="M-26,-62 Q-23,-58 -20,-62" fill="none" stroke="#BE185D" stroke-width="1.6" stroke-linecap="round"/>',
                '<path d="M8,-52 L38,-52 L42,-2 L4,-2 Z" fill="#BFDBFE" stroke="#2563EB" stroke-width="1.8"/>',
                '<circle cx="23" cy="-72" r="16.5" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.7"/>',
                '<path d="M7,-76 Q23,-94 39,-76 Z" fill="#2B2D42"/>',
                '<circle cx="18" cy="-72" r="2.2" fill="#2B2D42"/><circle cx="28" cy="-72" r="2.2" fill="#2B2D42"/>',
                '<path d="M20,-66 Q23,-62 26,-66" fill="none" stroke="#2563EB" stroke-width="1.6" stroke-linecap="round"/>',
                '<path d="M-4,-82 Q0,-90 4,-82 Q8,-90 12,-82 Q4,-72 4,-70 Q-4,-72 -4,-82 Z" fill="#F43F5E" opacity="0.88"/>',
            ]
        )
    elif kind == "mom":
        out.extend(
            [
                '<path d="M-24,-80 Q-30,-52 -22,-42 M24,-80 Q30,-52 22,-42" fill="none" stroke="#3B2F2F" stroke-width="7.5" stroke-linecap="round"/>',
                '<path d="M-22,-54 Q0,-57 22,-54 L31,-2 Q0,4 -31,-2 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="2"/>',
                '<path d="M-11,-54 L11,-54 L14,-2 L-14,-2 Z" fill="#FFF1F2"/>',
                '<circle cx="0" cy="-76" r="21" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-80 Q-8,-102 0,-98 Q10,-102 21,-80 Q8,-87 0,-82 Q-8,-87 -21,-80 Z" fill="#3B2F2F"/>',
                *_cute_face(-74, 7.2, "#BE185D"),
                '<rect x="18" y="-42" width="24" height="19" rx="3.5" fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>',
                '<line x1="30" y1="-42" x2="30" y2="-23" stroke="#B45309" stroke-width="1.4"/>',
            ]
        )
    elif kind == "nine_deer":
        out.extend(
            [
                '<ellipse cx="0" cy="-26" rx="28" ry="18" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>',
                '<circle cx="-11" cy="-26" r="5.5" fill="#FCA5A5"/><circle cx="3" cy="-22" r="5.5" fill="#93C5FD"/><circle cx="15" cy="-30" r="5" fill="#86EFAC"/>',
                '<line x1="-14" y1="-10" x2="-14" y2="2" stroke="#B45309" stroke-width="3.4" stroke-linecap="round"/>',
                '<line x1="14" y1="-10" x2="14" y2="2" stroke="#B45309" stroke-width="3.4" stroke-linecap="round"/>',
                '<path d="M-8,-76 L-19,-97 M-15,-89 L-6,-95 M8,-76 L19,-97 M15,-89 L6,-95" stroke="#D97706" stroke-width="2.6" stroke-linecap="round"/>',
                '<circle cx="0" cy="-60" r="19" fill="#FFFBEB" stroke="#B45309" stroke-width="1.9"/>',
                *_cute_face(-60, 6.4, "#B45309"),
            ]
        )
    elif kind == "zodiac_mouse":
        out.extend(
            [
                '<ellipse cx="0" cy="-24" rx="23" ry="22" fill="#E2E8F0" stroke="#475569" stroke-width="2"/>',
                '<ellipse cx="0" cy="-22" rx="13" ry="13" fill="#FFFFFF"/>',
                '<circle cx="-18" cy="-71" r="11" fill="#F8FAFC" stroke="#475569" stroke-width="1.8"/>',
                '<circle cx="18" cy="-71" r="11" fill="#F8FAFC" stroke="#475569" stroke-width="1.8"/>',
                '<circle cx="-18" cy="-71" r="5.5" fill="#FBCFE8"/><circle cx="18" cy="-71" r="5.5" fill="#FBCFE8"/>',
                '<circle cx="0" cy="-56" r="19" fill="#F8FAFC" stroke="#475569" stroke-width="1.9"/>',
                *_cute_face(-56, 6.5, "#EC4899"),
                '<circle cx="0" cy="-52" r="2.6" fill="#EC4899"/>',
                '<polygon points="-10,-40 0,-36 -10,-32 10,-40 0,-36 10,-32" fill="#EF4444" stroke="#991B1B" stroke-width="1.2"/>',
            ]
        )
    elif kind == "pangu_giant":
        out.extend(
            [
                '<rect x="-25" y="-52" width="50" height="48" rx="16" fill="#BBF7D0" stroke="#15803D" stroke-width="2"/>',
                '<path d="M-25,-34 Q0,-20 25,-34" fill="none" stroke="#F59E0B" stroke-width="5" stroke-linecap="round"/>',
                '<path d="M-18,-94 Q0,-108 18,-94" fill="none" stroke="#60A5FA" stroke-width="4.5" stroke-linecap="round"/>',
                '<circle cx="0" cy="-74" r="22" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.9"/>',
                '<path d="M-21,-79 Q-10,-96 0,-93 Q10,-96 21,-79 Q8,-84 0,-80 Q-8,-84 -21,-79 Z" fill="#3B2F2F"/>',
                *_cute_face(-72, 7.2, "#15803D"),
            ]
        )
    elif kind == "jingwei_bird":
        out.extend(
            [
                '<path d="M-26,-34 Q-48,-52 -38,-22 Q-28,-20 -24,-28 Z" fill="#60A5FA" stroke="#1D4ED8" stroke-width="1.6"/>',
                '<path d="M26,-34 Q48,-52 38,-22 Q28,-20 24,-28 Z" fill="#60A5FA" stroke="#1D4ED8" stroke-width="1.6"/>',
                '<ellipse cx="0" cy="-32" rx="26" ry="20" fill="#DBEAFE" stroke="#2563EB" stroke-width="2"/>',
                '<circle cx="0" cy="-60" r="19" fill="#FEF3C7" stroke="#B45309" stroke-width="1.9"/>',
                '<polygon points="0,-55 15,-50 0,-46" fill="#F59E0B" stroke="#B45309" stroke-width="1.4"/>',
                '<circle cx="20" cy="-49" r="5.5" fill="#F472B6" stroke="#BE185D" stroke-width="1.3"/>',
                *_cute_face(-61, 6.4, "#B45309"),
            ]
        )
    elif kind == "little_fox":
        out.extend(
            [
                '<path d="M16,-14 Q46,-28 42,-8 Q36,4 16,-8 Z" fill="#FB923C" stroke="#C2410C" stroke-width="1.8"/>',
                '<circle cx="38" cy="-14" r="5.5" fill="#FFF7ED"/>',
                '<ellipse cx="0" cy="-26" rx="24" ry="24" fill="#FDBA74" stroke="#C2410C" stroke-width="2"/>',
                '<ellipse cx="0" cy="-22" rx="13" ry="15" fill="#FFF7ED"/>',
                '<polygon points="-16,-74 -21,-96 -3,-78" fill="#FB923C" stroke="#C2410C" stroke-width="1.6"/>',
                '<polygon points="16,-74 21,-96 3,-78" fill="#FB923C" stroke="#C2410C" stroke-width="1.6"/>',
                '<circle cx="0" cy="-60" r="20" fill="#FDBA74" stroke="#C2410C" stroke-width="1.9"/>',
                '<ellipse cx="0" cy="-53" rx="12" ry="7.5" fill="#FFF7ED"/>',
                *_cute_face(-61, 6.8, "#9A3412"),
                '<circle cx="0" cy="-55" r="2.7" fill="#2B2D42"/>',
            ]
        )
    elif kind == "snowman":
        out.extend(
            [
                '<circle cx="0" cy="-22" r="25" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<circle cx="0" cy="-59" r="19" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<rect x="-17" y="-44" width="34" height="8" rx="4" fill="#60A5FA" stroke="#2563EB" stroke-width="1.4"/>',
                '<rect x="7" y="-40" width="7" height="16" rx="3" fill="#93C5FD" stroke="#2563EB" stroke-width="1.2"/>',
                '<polygon points="0,-59 15,-55 0,-52" fill="#F97316" stroke="#C2410C" stroke-width="1.2"/>',
                *_cute_face(-61, 6.5, "#2563EB"),
                '<circle cx="0" cy="-26" r="2.8" fill="#2B2D42"/><circle cx="0" cy="-14" r="2.8" fill="#2B2D42"/>',
            ]
        )
    elif kind == "ocean_girl":
        out.extend(
            [
                '<path d="M-24,-66 Q-32,-38 -22,-22 M24,-66 Q32,-38 22,-22" fill="none" stroke="#3B2F2F" stroke-width="8" stroke-linecap="round"/>',
                '<path d="M-24,-2 L-18,-48 L18,-48 L24,-2 Z" fill="#FED7AA" stroke="#C2410C" stroke-width="2"/>',
                '<rect x="-19" y="-22" width="38" height="8" rx="3" fill="#FB7185" stroke="#BE185D" stroke-width="1.2"/>',
                '<circle cx="0" cy="-66" r="20.5" fill="#FDE68A" stroke="#92400E" stroke-width="1.9"/>',
                '<path d="M-21,-70 Q-10,-90 0,-88 Q10,-90 21,-70 Q8,-77 0,-72 Q-8,-77 -21,-70 Z" fill="#3B2F2F"/>',
                '<circle cx="17" cy="-79" r="7.5" fill="#F472B6" stroke="#BE185D" stroke-width="1.3"/>',
                '<circle cx="17" cy="-79" r="2.5" fill="#FEF08A"/>',
                *_cute_face(-64, 6.8, "#BE185D"),
            ]
        )
    elif kind == "lion_cub":
        out.extend(
            [
                '<ellipse cx="0" cy="-26" rx="25" ry="24" fill="#FDE68A" stroke="#B45309" stroke-width="2"/>',
                '<ellipse cx="0" cy="-22" rx="14" ry="15" fill="#FFFBEB"/>',
                '<circle cx="0" cy="-62" r="27" fill="#FB923C" stroke="#C2410C" stroke-width="1.9" stroke-dasharray="6,3"/>',
                '<circle cx="-15" cy="-79" r="7" fill="#FDE68A" stroke="#B45309" stroke-width="1.6"/>',
                '<circle cx="15" cy="-79" r="7" fill="#FDE68A" stroke="#B45309" stroke-width="1.6"/>',
                '<circle cx="0" cy="-62" r="20" fill="#FEF3C7" stroke="#B45309" stroke-width="1.9"/>',
                *_cute_face(-62, 6.8, "#92400E"),
                '<polygon points="-4,-57 4,-57 0,-53" fill="#92400E"/>',
            ]
        )
    elif kind == "red_panda":
        out.extend(
            [
                '<ellipse cx="29" cy="-16" rx="19" ry="10" fill="#FB923C" stroke="#9A3412" stroke-width="1.8"/>',
                '<line x1="22" y1="-25" x2="22" y2="-7" stroke="#9A3412" stroke-width="3"/><line x1="34" y1="-25" x2="34" y2="-7" stroke="#9A3412" stroke-width="3"/>',
                '<ellipse cx="0" cy="-26" rx="26" ry="25" fill="#FDBA74" stroke="#9A3412" stroke-width="2"/>',
                '<circle cx="-15" cy="-79" r="7.5" fill="#FFF7ED" stroke="#9A3412" stroke-width="1.6"/>',
                '<circle cx="15" cy="-79" r="7.5" fill="#FFF7ED" stroke="#9A3412" stroke-width="1.6"/>',
                '<circle cx="0" cy="-62" r="20.5" fill="#FB923C" stroke="#9A3412" stroke-width="1.9"/>',
                '<ellipse cx="0" cy="-56" rx="12" ry="7.5" fill="#FFF7ED"/>',
                *_cute_face(-63, 7.0, "#7C2D12"),
                '<circle cx="0" cy="-58" r="2.6" fill="#2B2D42"/>',
            ]
        )
    elif kind == "flying_elephant":
        out.extend(
            [
                '<ellipse cx="-27" cy="-58" rx="18" ry="22" fill="#E2E8F0" stroke="#475569" stroke-width="1.8"/>',
                '<ellipse cx="27" cy="-58" rx="18" ry="22" fill="#E2E8F0" stroke="#475569" stroke-width="1.8"/>',
                '<ellipse cx="-26" cy="-57" rx="11" ry="14" fill="#FBCFE8" opacity="0.65"/>',
                '<ellipse cx="26" cy="-57" rx="11" ry="14" fill="#FBCFE8" opacity="0.65"/>',
                '<ellipse cx="0" cy="-26" rx="25" ry="24" fill="#CBD5E1" stroke="#475569" stroke-width="2"/>',
                '<circle cx="0" cy="-60" r="20" fill="#CBD5E1" stroke="#475569" stroke-width="1.9"/>',
                '<polygon points="-11,-78 11,-78 0,-96" fill="#FDE047" stroke="#B45309" stroke-width="1.5"/>',
                '<path d="M0,-54 Q13,-46 7,-35" fill="none" stroke="#64748B" stroke-width="6" stroke-linecap="round"/>',
                *_cute_face(-62, 7.2, "#475569"),
            ]
        )
    elif kind == "teacup":
        out.extend(
            [
                '<ellipse cx="0" cy="-4" rx="29" ry="7.5" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8"/>',
                '<path d="M-23,-54 L23,-54 L17,-8 L-17,-8 Z" fill="#FFFFFF" stroke="#D97706" stroke-width="2"/>',
                '<path d="M21,-44 Q35,-44 35,-30 Q35,-18 19,-18" fill="none" stroke="#D97706" stroke-width="3.4"/>',
                '<line x1="-21" y1="-46" x2="21" y2="-46" stroke="#F472B6" stroke-width="3.5"/>',
                *_cute_face(-31, 7.2, "#BE185D"),
            ]
        )
    elif kind == "dad":
        out.extend(
            [
                '<path d="M-26,-2 L-20,-52 Q0,-55 20,-52 L26,-2 Z" fill="#BFDBFE" stroke="#1D4ED8" stroke-width="2"/>',
                '<path d="M-8,-52 L0,-40 L8,-52" fill="#FFFFFF" stroke="#1D4ED8" stroke-width="1.4"/>',
                '<circle cx="0" cy="-70" r="20.5" fill="url(#skinGrad)" stroke="#9A3412" stroke-width="1.8"/>',
                '<path d="M-21,-74 Q-16,-95 0,-93 Q16,-95 21,-74 Q10,-81 0,-77 Q-10,-81 -21,-74 Z" fill="#2B2D42"/>',
                '<circle cx="-7.5" cy="-70" r="5.5" fill="#FFFFFF" fill-opacity="0.45" stroke="#2B2D42" stroke-width="1.6"/>',
                '<circle cx="7.5" cy="-70" r="5.5" fill="#FFFFFF" fill-opacity="0.45" stroke="#2B2D42" stroke-width="1.6"/>',
                '<line x1="-2" y1="-70" x2="2" y2="-70" stroke="#2B2D42" stroke-width="1.5"/>',
                *_cute_face(-68, 7.5, "#C85A32"),
            ]
        )
    else:  # bear_pudding or zodiac_trio
        out.extend(
            [
                '<ellipse cx="0" cy="-27" rx="26" ry="26" fill="#FDE68A" stroke="#92400E" stroke-width="2"/>',
                '<ellipse cx="0" cy="-22" rx="15" ry="16" fill="#FFFBEB"/>',
                '<circle cx="-17" cy="-81" r="8" fill="#FDE68A" stroke="#92400E" stroke-width="1.8"/>',
                '<circle cx="17" cy="-81" r="8" fill="#FDE68A" stroke="#92400E" stroke-width="1.8"/>',
                '<circle cx="-17" cy="-81" r="4" fill="#FDBA74"/><circle cx="17" cy="-81" r="4" fill="#FDBA74"/>',
                '<circle cx="0" cy="-64" r="20.5" fill="#FDE68A" stroke="#92400E" stroke-width="1.9"/>',
                '<ellipse cx="0" cy="-57" rx="7.5" ry="5.5" fill="#FFFBEB"/>',
                *_cute_face(-65, 7.2, "#78350F"),
                '<circle cx="0" cy="-59" r="2.6" fill="#78350F"/>',
                '<rect x="-19" y="-46" width="38" height="9" rx="4.5" fill="#F87171" stroke="#991B1B" stroke-width="1.4"/>',
                '<rect x="8" y="-41" width="7" height="14" rx="3" fill="#FCA5A5" stroke="#991B1B" stroke-width="1.2"/>',
            ]
        )

    if label:
        lw = max(60, _text_w(label, 12.5) + 22)
        out.append(
            f'<rect x="{_f1(-lw / 2 + 1.5)}" y="13.5" width="{_f1(lw)}" height="23" rx="11.5" '
            'fill="#CBD5E1" opacity="0.45"/>'
            f'<rect x="{_f1(-lw / 2)}" y="12" width="{_f1(lw)}" height="23" rx="11.5" '
            f'fill="#FFFFFF" stroke="{PAPER_BORDER}" stroke-width="1.4"/>'
        )
        out.append(
            f'<text x="0" y="28" text-anchor="middle" font-family="{FONT_HAND}" '
            f'font-size="12.5" font-weight="700" fill="{INK}">{escape(label)}</text>'
        )
    out.append("</g>")
    return out


# ---------------- Renderers ---------------- #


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
            f'fill="#FFFDF8" stroke="{PAPER_BORDER}" stroke-width="1.6"/>'
        )
        out.append(_tape(sx + 84, sy + 2, -4.0, "#FEF3C7"))
        out.append(_tape(sx + sw - 84, sy + 2, 3.5, "#FCE7F3"))

        # Soft circular storybook vignette on left
        mcx, mcy, mr = sx + 240.0, sy + 192.0, 162.0
        wash = {
            "starlight_bed": "#FEF3C7",
            "lantern_festival": "#E0E7FF",
            "moon_palace": "#EDE9FE",
            "ocean_palace": "#E0F2FE",
            "bamboo_garden": "#DCFCE7",
            "ancient_sky": "#FFF7ED",
        }.get(backdrop, "#FCE7F3")
        out.append(
            f'<circle cx="{_f1(mcx)}" cy="{_f1(mcy)}" r="{_f1(mr + 10)}" fill="{wash}" opacity="0.45"/>'
            f'<circle cx="{_f1(mcx)}" cy="{_f1(mcy)}" r="{_f1(mr)}" fill="#FFFDF9" '
            f'stroke="#D4B475" stroke-width="2.2" stroke-dasharray="7,4"/>'
            f'<path d="M{_f1(mcx - 134)},{_f1(mcy + 66)} Q{_f1(mcx)},{_f1(mcy + 40)} '
            f'{_f1(mcx + 134)},{_f1(mcy + 66)} A{_f1(mr)},{_f1(mr)} 0 0,1 {_f1(mcx - 134)},{_f1(mcy + 66)} Z" '
            f'fill="{wash}" opacity="0.72"/>'
        )
        # Cute corner stars around the medallion
        for dx, dy, sr in [(-148, -112, 8.5), (144, -104, 7.5), (0, -142, 9.5)]:
            out.append(
                f'<polygon points="{_star_points(mcx + dx, mcy + dy, sr, sr * 0.44)}" '
                f'fill="#FDE047" stroke="#B45309" stroke-width="1.2"/>'
            )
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
            tone = _tone(bub.get("tone"), "coral" if i == 0 else "purple")
            speaker = bub.get("speaker", "")
            lines = _wrap(bub.get("text", ""), rw_col - 34, 14.5, max_lines=3)
            bh = max(92.0, 34.0 + len(lines) * 23.0 + (22.0 if speaker else 0.0))
            out.extend(
                _sketch_rect(
                    rx_col,
                    cur_card_y,
                    rw_col,
                    bh,
                    fill=tone["fill"],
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
        panel_bgs = ["#EFF6FF", "#FFF7ED"]
        panel_grounds = ["#DCFCE7", "#FCE7F3"]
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
                f'fill="#FFFFFF" stroke="{panel_strokes[p_idx]}" stroke-width="1.3"/>'
                f'<text x="{_f1(px + 62)}" y="{_f1(sy + 28.5)}" text-anchor="middle" '
                f'font-family="{FONT_HAND}" font-size="12" font-weight="700" fill="{panel_strokes[p_idx]}">'
                f"{panel_tags[p_idx]}</text>"
            )
            # Speech bubble inside each panel
            if p_idx < len(bubbles):
                bub = bubbles[p_idx]
                tone = _tone(bub.get("tone"), "blue" if p_idx == 0 else "coral")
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
                        fill=tone["fill"],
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
        out.append(_tape(sx + 84, sy + 2, -4.0, "#FEF3C7"))
        out.append(_tape(sx + sw - 84, sy + 2, 3.5, "#FCE7F3"))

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
                for dx, dy, sc in [(-64, 4, 1.0), (0, -10, 1.2), (64, 4, 0.95)]:
                    out.append(
                        f'<g transform="translate({_f1(px_mid + dx)},{_f1(py_mid + dy)}) scale({_f1(sc)})">'
                        f'<path d="M0,4 C-10,-6 -12,-14 -5,-14 C-1,-14 0,-9 0,-9 C0,-9 1,-14 5,-14 C12,-14 10,-6 0,4 Z" '
                        f'fill="#FDA4AF" stroke="#BE185D" stroke-width="1.3" opacity="0.88"/></g>'
                    )
            elif prop == "sparkles":
                for dx, dy, r in [(-76, 0, 8.5), (0, -12, 11), (76, 0, 8.5)]:
                    out.append(
                        f'<polygon points="{_star_points(px_mid + dx, py_mid + dy, r, r * 0.42)}" '
                        f'fill="#FDE047" stroke="#B45309" stroke-width="1.2" opacity="0.9"/>'
                    )
            elif prop == "music_notes":
                for dx, dy, col in [
                    (-72, 4, "#6D28D9"),
                    (0, -10, "#2563EB"),
                    (72, 4, "#BE185D"),
                ]:
                    out.append(_mini_doodle("music", px_mid + dx, py_mid + dy, col))
            elif prop == "bubbles":
                for dx, dy, r, col in [
                    (-72, 4, 10, "#93C5FD"),
                    (-8, -12, 13, "#FBCFE8"),
                    (64, -2, 9, "#86EFAC"),
                ]:
                    out.append(
                        f'<circle cx="{_f1(px_mid + dx)}" cy="{_f1(py_mid + dy)}" r="{r}" '
                        f'fill="{col}" fill-opacity="0.45" stroke="#2563EB" stroke-width="1.4"/>'
                    )
            elif prop == "flowers":
                for dx, dy, col in [
                    (-78, 6, "#FBCFE8"),
                    (0, -6, "#FDE68A"),
                    (78, 6, "#DDD6FE"),
                ]:
                    out.append(
                        f'<g transform="translate({_f1(px_mid + dx)},{_f1(py_mid + dy)})">'
                        f'<circle cx="-6" cy="0" r="5" fill="{col}"/><circle cx="6" cy="0" r="5" fill="{col}"/>'
                        f'<circle cx="0" cy="-6" r="5" fill="{col}"/><circle cx="0" cy="6" r="5" fill="{col}"/>'
                        f'<circle cx="0" cy="0" r="3.5" fill="#F59E0B"/></g>'
                    )
            elif prop == "lotus_lamps":
                for dx, dy in [(-78, 8), (0, -4), (78, 8)]:
                    out.append(
                        f'<g transform="translate({_f1(px_mid + dx)},{_f1(py_mid + dy)})">'
                        f'<ellipse cx="0" cy="4" rx="16" ry="6" fill="#86EFAC" stroke="#15803D" stroke-width="1.2"/>'
                        f'<path d="M-10,2 Q0,-14 10,2 Z" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.2"/>'
                        f'<circle cx="0" cy="-4" r="3.5" fill="#FDE047"/></g>'
                    )

        # Place 1-2 speech bubbles cleanly in upper scene zone (non-overlapping)
        bubble_slots = [(sx + 28, sy + 22), (sx + sw - 348, sy + 22)]
        for i, bub in enumerate(bubbles[:2]):
            bx, by = bubble_slots[i]
            bw = 320.0
            tone = _tone(bub.get("tone"), "amber" if i == 0 else "blue")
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
                    fill=tone["fill"],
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
            fill="#FEF3C7",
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
            fill="#DBEAFE",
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
        return f'<polygon points="{_star_points(cx, cy, 13, 6)}" fill="#FDE047" stroke="{stroke}" stroke-width="1.5"/>'
    if icon == "book":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<rect x="-13" y="-10" width="13" height="20" rx="2" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"/>'
            f'<rect x="0" y="-10" width="13" height="20" rx="2" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.5"/>'
            f"</g>"
        )
    if icon == "ball":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<circle r="12" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.6"/>'
            f'<path d="M-10,-5 Q0,4 10,-5 M-8,8 Q0,-2 8,8" fill="none" stroke="{stroke}" stroke-width="1.3"/>'
            f"</g>"
        )
    if icon == "music":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})" stroke="{stroke}" stroke-width="1.8" fill="none">'
            f'<path d="M-4,8 L-4,-8 L10,-11 L10,5"/>'
            f'<circle cx="-7" cy="8" r="3.5" fill="{stroke}"/>'
            f'<circle cx="7" cy="5" r="3.5" fill="{stroke}"/>'
            f"</g>"
        )
    if icon == "clock":
        return (
            f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
            f'<circle r="12" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.6"/>'
            f'<line x1="0" y1="0" x2="0" y2="-7" stroke="{stroke}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<line x1="0" y1="0" x2="6" y2="2" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round"/>'
            f"</g>"
        )
    return (
        f'<g transform="translate({_f1(cx)},{_f1(cy)})">'
        f'<circle r="11" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.6" stroke-dasharray="4,2"/>'
        f'<circle r="4.5" fill="{stroke}"/>'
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
        tone = _tone(card.get("tone"), default_tones[idx % len(default_tones)])
        crng = _rng(seed, f"card_{idx}")
        out.extend(
            _sketch_rect(
                cx,
                card_y,
                card_w,
                card_h,
                fill=tone["fill"],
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
            f'rx="12" fill="#FFFFFF" stroke="{tone["stroke"]}" stroke-width="1.3"/>'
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
                f'rx="9" fill="#FFFFFF" fill-opacity="0.88" stroke="{tone["stroke"]}" stroke-width="1.2"/>'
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
            fill="#FEF3C7",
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
