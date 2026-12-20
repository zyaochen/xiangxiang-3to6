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
        "</defs>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="{PAPER_BG}"/>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="url(#dotGrid)"/>',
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
            f'rx="14" fill="#EAF4FF"/>'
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
            f'rx="14" fill="#FFEDD5"/>'
        )
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(ground_y - 42)}" r="46" fill="#FDE68A" stroke="#F59E0B" stroke-width="1.8" opacity="0.85"/>'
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
            f'rx="14" fill="#EDE9FE"/>'
        )
        for lx, ly in [
            (w * 0.36, 62),
            (w * 0.5, 42),
            (w * 0.64, 68),
            (w * 0.44, 108),
            (w * 0.57, 112),
        ]:
            out.append(
                f'<rect x="{_f1(x + lx - 10)}" y="{_f1(y + ly - 14)}" width="20" height="26" rx="6" '
                f'fill="#FDE68A" stroke="#D97706" stroke-width="1.4"/>'
                f'<circle cx="{_f1(x + lx)}" cy="{_f1(y + ly + 4)}" r="4" fill="#F59E0B"/>'
            )
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y)} Q{_f1(x + w * 0.5)},{_f1(ground_y - 16)} '
            f"{_f1(x + w - 2)},{_f1(ground_y)} L{_f1(x + w - 2)},{_f1(y + h - 2)} "
            f'L{_f1(x + 2)},{_f1(y + h - 2)} Z" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.6"/>'
        )

    else:  # rainbow_forest or park_meadow (warm sunny green meadow + magic tree)
        out.append(
            f'<rect x="{_f1(x + 2)}" y="{_f1(y + 2)}" width="{_f1(w - 4)}" height="{_f1(h - 70)}" '
            f'rx="14" fill="#F0F9FF"/>'
        )
        out.append(
            f'<circle cx="{_f1(x + w * 0.5)}" cy="{_f1(y + 56)}" r="24" fill="#FDE68A" stroke="#F59E0B" stroke-width="1.8"/>'
        )
        # Rainbow arc if rainbow_forest
        if kind == "rainbow_forest":
            for idx, col in enumerate(["#F87171", "#FBBF24", "#34D399", "#60A5FA"]):
                rr = 200 - idx * 9
                out.append(
                    f'<path d="M{_f1(x + w * 0.5 - rr)},{_f1(ground_y + 10)} '
                    f'A{rr},{rr - 55} 0 0,1 {_f1(x + w * 0.5 + rr)},{_f1(ground_y + 10)}" '
                    f'fill="none" stroke="{col}" stroke-width="5" opacity="0.5"/>'
                )
        # Meadow hills
        out.append(
            f'<path d="M{_f1(x + 2)},{_f1(ground_y + 4)} Q{_f1(x + w * 0.25)},{_f1(ground_y - 24)} '
            f"{_f1(x + w * 0.55)},{_f1(ground_y + 2)} T{_f1(x + w - 2)},{_f1(ground_y - 10)} "
            f'L{_f1(x + w - 2)},{_f1(y + h - 2)} L{_f1(x + 2)},{_f1(y + h - 2)} Z" '
            f'fill="#DCFCE7" stroke="#15803D" stroke-width="1.6"/>'
        )
        # Big storybook tree on left
        tx, ty = x + 106, ground_y - 24
        out.append(
            f'<rect x="{_f1(tx - 10)}" y="{_f1(ty - 48)}" width="20" height="62" rx="6" fill="#D97706" stroke="#78350F" stroke-width="1.6"/>'
            f'<circle cx="{_f1(tx)}" cy="{_f1(ty - 72)}" r="40" fill="#86EFAC" stroke="#15803D" stroke-width="1.8"/>'
            f'<circle cx="{_f1(tx - 26)}" cy="{_f1(ty - 58)}" r="26" fill="#BBF7D0" stroke="#15803D" stroke-width="1.5"/>'
            f'<circle cx="{_f1(tx + 28)}" cy="{_f1(ty - 58)}" r="26" fill="#BBF7D0" stroke="#15803D" stroke-width="1.5"/>'
        )

    return out


# ---------------- Hand-drawn Cute Storybook Characters ---------------- #


def _draw_character(kind: str, cx: float, cy: float, label: str = "") -> list[str]:
    """Draw a charming hand-drawn storybook character centered horizontally at cx, standing at cy."""
    out: list[str] = [f'<g transform="translate({_f1(cx)},{_f1(cy)})">']
    # Soft ground shadow
    out.append('<ellipse cx="0" cy="4" rx="34" ry="8" fill="#CBD5E1" opacity="0.55"/>')

    if kind == "xiangxiang":
        # Twin buns girl with star dress & magic wand
        out.extend(
            [
                '<path d="M-20,-42 L20,-42 L30,-2 L-30,-2 Z" fill="#FDE2E4" stroke="#BE185D" stroke-width="2"/>',
                '<polygon points="'
                + _star_points(0, -22, 8, 3.6)
                + '" fill="#FBBF24" stroke="#B45309" stroke-width="1.1"/>',
                '<circle cx="0" cy="-64" r="22" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<circle cx="-21" cy="-78" r="9" fill="#2B2D42"/>',
                '<circle cx="21" cy="-78" r="9" fill="#2B2D42"/>',
                '<circle cx="-21" cy="-78" r="3.4" fill="#F59E0B"/>',
                '<circle cx="21" cy="-78" r="3.4" fill="#F59E0B"/>',
                '<circle cx="-7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<circle cx="-12" cy="-60" r="3.2" fill="#FDA4AF" opacity="0.7"/>',
                '<circle cx="12" cy="-60" r="3.2" fill="#FDA4AF" opacity="0.7"/>',
                '<path d="M-5,-58 Q0,-52 5,-58" fill="none" stroke="#BE185D" stroke-width="1.8" stroke-linecap="round"/>',
                '<line x1="20" y1="-34" x2="46" y2="-62" stroke="#B45309" stroke-width="2.4" stroke-linecap="round"/>',
                '<polygon points="'
                + _star_points(48, -66, 11, 5)
                + '" fill="#FDE047" stroke="#B45309" stroke-width="1.4"/>',
            ]
        )
    elif kind == "snow_princess":
        out.extend(
            [
                '<path d="M-18,-48 L18,-48 L34,-2 L-34,-2 Z" fill="#DBEAFE" stroke="#2563EB" stroke-width="2"/>',
                '<path d="M-22,-42 Q-38,-22 -34,-4 M22,-42 Q38,-22 34,-4" fill="none" stroke="#93C5FD" stroke-width="3" stroke-linecap="round"/>',
                '<circle cx="0" cy="-70" r="21" fill="#FFF7ED" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M-20,-74 Q0,-96 20,-74" fill="#FDE68A" stroke="#B45309" stroke-width="1.6"/>',
                '<polygon points="-11,-88 -13,-100 -4,-93 0,-103 4,-93 13,-100 11,-88" fill="#FBBF24" stroke="#B45309" stroke-width="1.4"/>',
                '<circle cx="-7" cy="-72" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-72" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-64 Q0,-59 5,-64" fill="none" stroke="#2563EB" stroke-width="1.7" stroke-linecap="round"/>',
                '<circle cx="32" cy="-46" r="10" fill="#E0F2FE" stroke="#0284C7" stroke-width="1.6" stroke-dasharray="3,2"/>',
            ]
        )
    elif kind == "nezha":
        out.extend(
            [
                # Red ribbon sash behind
                '<path d="M-38,-50 Q-16,-78 0,-54 Q18,-30 42,-58" fill="none" stroke="#EF4444" stroke-width="5" stroke-linecap="round" opacity="0.72"/>',
                # Fire wheels under feet
                '<circle cx="-16" cy="-4" r="11" fill="#FEF3C7" stroke="#DC2626" stroke-width="2.2" stroke-dasharray="5,3"/>',
                '<circle cx="16" cy="-4" r="11" fill="#FEF3C7" stroke="#DC2626" stroke-width="2.2" stroke-dasharray="5,3"/>',
                # Tunic
                '<path d="M-19,-46 L19,-46 L23,-14 L-23,-14 Z" fill="#FEE2E2" stroke="#DC2626" stroke-width="2"/>',
                '<polygon points="-12,-42 12,-42 0,-22" fill="#EF4444" stroke="#991B1B" stroke-width="1.4"/>',
                # Head & double buns
                '<circle cx="0" cy="-68" r="21" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<circle cx="-18" cy="-84" r="8.5" fill="#2B2D42"/>',
                '<circle cx="18" cy="-84" r="8.5" fill="#2B2D42"/>',
                '<path d="M-24,-84 L-12,-84 M12,-84 L24,-84" stroke="#EF4444" stroke-width="2.5"/>',
                '<circle cx="-7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<path d="M-6,-62 Q0,-56 6,-62" fill="none" stroke="#DC2626" stroke-width="1.8" stroke-linecap="round"/>',
            ]
        )
    elif kind == "wukong":
        out.extend(
            [
                # Somersault cloud under feet
                '<ellipse cx="0" cy="-4" rx="34" ry="11" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<circle cx="-18" cy="-8" r="9" fill="#FFFFFF" stroke="#60A5FA" stroke-width="1.6"/>',
                '<circle cx="18" cy="-8" r="9" fill="#FFFFFF" stroke="#60A5FA" stroke-width="1.6"/>',
                # Golden robe & tiger skirt
                '<rect x="-18" y="-48" width="36" height="34" rx="9" fill="#FEF08A" stroke="#B45309" stroke-width="2"/>',
                '<rect x="-18" y="-26" width="36" height="12" rx="4" fill="#FDBA74" stroke="#9A3412" stroke-width="1.6"/>',
                # Monkey head & headband
                '<circle cx="0" cy="-68" r="21" fill="#FDE68A" stroke="#92400E" stroke-width="2"/>',
                '<circle cx="-21" cy="-68" r="6" fill="#FDE68A" stroke="#92400E" stroke-width="1.6"/>',
                '<circle cx="21" cy="-68" r="6" fill="#FDE68A" stroke="#92400E" stroke-width="1.6"/>',
                '<path d="M-19,-79 Q0,-86 19,-79" fill="none" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<path d="M-6,-60 Q0,-54 6,-60" fill="none" stroke="#92400E" stroke-width="1.8" stroke-linecap="round"/>',
                # Golden staff
                '<line x1="24" y1="-84" x2="36" y2="-10" stroke="#D97706" stroke-width="5" stroke-linecap="round"/>',
                '<line x1="24" y1="-84" x2="26" y2="-72" stroke="#DC2626" stroke-width="5"/>',
            ]
        )
    elif kind == "nuwa":
        out.extend(
            [
                '<path d="M-24,-46 L24,-46 L30,-2 L-30,-2 Z" fill="#CCFBF1" stroke="#0F766E" stroke-width="2"/>',
                '<path d="M-36,-44 Q0,-76 36,-44" fill="none" stroke="#2DD4BF" stroke-width="4.5" stroke-linecap="round" opacity="0.8"/>',
                '<circle cx="0" cy="-68" r="21" fill="#FFF7ED" stroke="#2B2D42" stroke-width="2"/>',
                '<circle cx="0" cy="-91" r="8" fill="#2B2D42"/>',
                '<circle cx="-7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-62 Q0,-57 5,-62" fill="none" stroke="#0F766E" stroke-width="1.7" stroke-linecap="round"/>',
                # Five-color stones floating beside
                '<circle cx="32" cy="-58" r="6" fill="#F87171" stroke="#991B1B" stroke-width="1.2"/>',
                '<circle cx="42" cy="-46" r="6" fill="#FBBF24" stroke="#B45309" stroke-width="1.2"/>',
                '<circle cx="32" cy="-34" r="6" fill="#34D399" stroke="#15803D" stroke-width="1.2"/>',
                '<circle cx="44" cy="-24" r="5.5" fill="#60A5FA" stroke="#1E3A8A" stroke-width="1.2"/>',
                '<circle cx="34" cy="-14" r="5.5" fill="#C084FC" stroke="#6D28D9" stroke-width="1.2"/>',
            ]
        )
    elif kind == "mulan":
        out.extend(
            [
                '<path d="M-28,-46 Q-36,-18 -24,-2 L24,-2 Q36,-18 28,-46 Z" fill="#FECACA" stroke="#B91C1C" stroke-width="2"/>',
                '<rect x="-15" y="-46" width="30" height="40" rx="6" fill="#FEF3C7" stroke="#92400E" stroke-width="1.8"/>',
                '<circle cx="0" cy="-68" r="21" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M6,-88 Q24,-96 28,-74" fill="none" stroke="#2B2D42" stroke-width="6" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.4" fill="#2B2D42"/>',
                '<path d="M-5,-61 Q0,-56 5,-61" fill="none" stroke="#B91C1C" stroke-width="1.8" stroke-linecap="round"/>',
            ]
        )
    elif kind == "change":
        out.extend(
            [
                '<path d="M-20,-46 L20,-46 L32,-2 L-32,-2 Z" fill="#EDE9FE" stroke="#6D28D9" stroke-width="2"/>',
                '<path d="M-38,-56 Q0,-26 38,-56" fill="none" stroke="#C4B5FD" stroke-width="4.5" stroke-linecap="round"/>',
                '<circle cx="0" cy="-68" r="21" fill="#FFF7ED" stroke="#2B2D42" stroke-width="2"/>',
                '<circle cx="0" cy="-90" r="8" fill="#2B2D42"/>',
                '<circle cx="-7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-61 Q0,-56 5,-61" fill="none" stroke="#6D28D9" stroke-width="1.7" stroke-linecap="round"/>',
                # Jade rabbit beside
                '<ellipse cx="34" cy="-14" rx="12" ry="11" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.6"/>',
                '<ellipse cx="30" cy="-30" rx="3.5" ry="9" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.4"/>',
                '<ellipse cx="38" cy="-30" rx="3.5" ry="9" fill="#FFFFFF" stroke="#6D28D9" stroke-width="1.4"/>',
            ]
        )
    elif kind == "rabbit_detective":
        out.extend(
            [
                '<rect x="-18" y="-44" width="36" height="40" rx="10" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="2"/>',
                '<circle cx="0" cy="-64" r="20" fill="#F8FAFC" stroke="#334155" stroke-width="2"/>',
                '<ellipse cx="-9" cy="-95" rx="6" ry="17" fill="#F8FAFC" stroke="#334155" stroke-width="1.8"/>',
                '<ellipse cx="9" cy="-95" rx="6" ry="17" fill="#F8FAFC" stroke="#334155" stroke-width="1.8"/>',
                '<ellipse cx="-9" cy="-95" rx="2.6" ry="11" fill="#FBCFE8"/>',
                '<ellipse cx="9" cy="-95" rx="2.6" ry="11" fill="#FBCFE8"/>',
                '<circle cx="-7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<polygon points="-3,-60 3,-60 0,-56" fill="#EC4899"/>',
                # Magnifying glass
                '<circle cx="30" cy="-34" r="10" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>',
                '<line x1="22" y1="-26" x2="14" y2="-18" stroke="#B45309" stroke-width="3" stroke-linecap="round"/>',
            ]
        )
    elif kind == "little_dragon":
        out.extend(
            [
                '<ellipse cx="0" cy="-30" rx="28" ry="26" fill="#DCFCE7" stroke="#15803D" stroke-width="2"/>',
                '<ellipse cx="0" cy="-24" rx="16" ry="16" fill="#FEF3C7"/>',
                '<circle cx="0" cy="-64" r="20" fill="#BBF7D0" stroke="#15803D" stroke-width="2"/>',
                '<polygon points="-14,-82 -8,-94 -4,-80" fill="#FBBF24" stroke="#B45309" stroke-width="1.4"/>',
                '<polygon points="14,-82 8,-94 4,-80" fill="#FBBF24" stroke="#B45309" stroke-width="1.4"/>',
                '<circle cx="-7" cy="-66" r="2.5" fill="#2B2D42"/>',
                '<circle cx="7" cy="-66" r="2.5" fill="#2B2D42"/>',
                '<path d="M-5,-58 Q0,-53 5,-58" fill="none" stroke="#15803D" stroke-width="1.8" stroke-linecap="round"/>',
                # Rainbow bubbles instead of fire!
                '<circle cx="30" cy="-66" r="7" fill="#FBCFE8" stroke="#BE185D" stroke-width="1.4" opacity="0.85"/>',
                '<circle cx="44" cy="-76" r="9" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.4" opacity="0.85"/>',
            ]
        )
    elif kind == "mermaid":
        out.extend(
            [
                '<path d="M-16,-44 L16,-44 L14,-14 Q26,-2 34,-12 Q24,4 0,0 Q-18,0 -16,-44 Z" fill="#99F6E4" stroke="#0F766E" stroke-width="2"/>',
                '<circle cx="0" cy="-66" r="21" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M-21,-70 Q-26,-40 -18,-30 M21,-70 Q26,-40 18,-30" fill="none" stroke="#C85A32" stroke-width="5" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-68" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-68" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-60 Q0,-55 5,-60" fill="none" stroke="#BE185D" stroke-width="1.7" stroke-linecap="round"/>',
                # Glowing shell book
                '<rect x="22" y="-44" width="22" height="18" rx="4" fill="#FEF08A" stroke="#B45309" stroke-width="1.6"/>',
            ]
        )
    elif kind == "maliang":
        out.extend(
            [
                '<rect x="-18" y="-46" width="36" height="42" rx="8" fill="#E0E7FF" stroke="#4338CA" stroke-width="2"/>',
                '<circle cx="0" cy="-68" r="20" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<circle cx="0" cy="-90" r="7" fill="#2B2D42"/>',
                '<circle cx="-7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-70" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-61 Q0,-56 5,-61" fill="none" stroke="#4338CA" stroke-width="1.8" stroke-linecap="round"/>',
                # Giant magic paintbrush
                '<line x1="20" y1="-26" x2="46" y2="-76" stroke="#92400E" stroke-width="4.5" stroke-linecap="round"/>',
                '<polygon points="44,-74 54,-88 52,-70" fill="#F59E0B" stroke="#B45309" stroke-width="1.4"/>',
            ]
        )
    elif kind == "mom_dad":
        out.extend(
            [
                # Mom (left) & Dad (right) smiling together
                '<rect x="-36" y="-48" width="28" height="44" rx="10" fill="#FCE7F3" stroke="#BE185D" stroke-width="1.8"/>',
                '<circle cx="-22" cy="-68" r="16" fill="#FFF3E0" stroke="#2B2D42" stroke-width="1.8"/>',
                '<rect x="8" y="-52" width="30" height="48" rx="10" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.8"/>',
                '<circle cx="23" cy="-72" r="16" fill="#FFF3E0" stroke="#2B2D42" stroke-width="1.8"/>',
                '<path d="M-4,-78 Q0,-86 4,-78 Q8,-86 12,-78 Q4,-68 4,-66 Q-4,-68 -4,-78 Z" fill="#F43F5E" opacity="0.8"/>',
            ]
        )
    elif kind == "mom":
        # Warm smiling Xiangxiang's Mom in rose cardigan holding a storybook
        out.extend(
            [
                '<path d="M-22,-54 L22,-54 L30,-2 L-30,-2 Z" fill="#FCE7F3" stroke="#BE185D" stroke-width="2"/>',
                '<circle cx="0" cy="-76" r="21" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M-22,-80 Q0,-104 22,-80 Q26,-56 18,-48 M-22,-80 Q-26,-56 -18,-48" fill="none" stroke="#2B2D42" stroke-width="4" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-78" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-78" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-69 Q0,-63 5,-69" fill="none" stroke="#BE185D" stroke-width="1.8" stroke-linecap="round"/>',
                # Storybook held in hand
                '<rect x="18" y="-42" width="24" height="18" rx="3" fill="#FEF3C7" stroke="#B45309" stroke-width="1.6"/>',
                '<line x1="30" y1="-42" x2="30" y2="-24" stroke="#B45309" stroke-width="1.4"/>',
            ]
        )
    elif kind == "nine_deer":
        # Graceful rainbow nine-colored deer with antlers
        out.extend(
            [
                '<ellipse cx="0" cy="-26" rx="28" ry="18" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>',
                '<circle cx="-10" cy="-26" r="5" fill="#FCA5A5"/>',
                '<circle cx="4" cy="-22" r="5" fill="#93C5FD"/>',
                '<circle cx="14" cy="-30" r="4.5" fill="#86EFAC"/>',
                '<line x1="-14" y1="-10" x2="-14" y2="2" stroke="#B45309" stroke-width="3"/>',
                '<line x1="14" y1="-10" x2="14" y2="2" stroke="#B45309" stroke-width="3"/>',
                '<circle cx="0" cy="-60" r="18" fill="#FFFBEB" stroke="#B45309" stroke-width="2"/>',
                '<path d="M-8,-76 L-18,-96 M-14,-88 L-6,-94 M8,-76 L18,-96 M14,-88 L6,-94" stroke="#D97706" stroke-width="2.4" stroke-linecap="round"/>',
                '<circle cx="-6" cy="-62" r="2.2" fill="#2B2D42"/>',
                '<circle cx="6" cy="-62" r="2.2" fill="#2B2D42"/>',
                '<path d="M-4,-54 Q0,-50 4,-54" fill="none" stroke="#B45309" stroke-width="1.6" stroke-linecap="round"/>',
            ]
        )
    elif kind == "zodiac_mouse":
        # Clever little zodiac mouse with round ears & red bow
        out.extend(
            [
                '<ellipse cx="0" cy="-24" rx="22" ry="22" fill="#F1F5F9" stroke="#475569" stroke-width="2"/>',
                '<circle cx="0" cy="-56" r="18" fill="#F8FAFC" stroke="#475569" stroke-width="2"/>',
                '<circle cx="-18" cy="-70" r="10" fill="#F8FAFC" stroke="#475569" stroke-width="1.8"/>',
                '<circle cx="18" cy="-70" r="10" fill="#F8FAFC" stroke="#475569" stroke-width="1.8"/>',
                '<circle cx="-18" cy="-70" r="5" fill="#FBCFE8"/>',
                '<circle cx="18" cy="-70" r="5" fill="#FBCFE8"/>',
                '<circle cx="-6" cy="-58" r="2.2" fill="#2B2D42"/>',
                '<circle cx="6" cy="-58" r="2.2" fill="#2B2D42"/>',
                '<circle cx="0" cy="-51" r="2.5" fill="#EC4899"/>',
                '<polygon points="-10,-40 0,-36 -10,-32 10,-40 0,-36 10,-32" fill="#EF4444" stroke="#991B1B" stroke-width="1.2"/>',
            ]
        )
    elif kind == "pangu_giant":
        # Gentle smiling mythic builder with rainbow cloud sash
        out.extend(
            [
                '<rect x="-24" y="-52" width="48" height="48" rx="14" fill="#DCFCE7" stroke="#15803D" stroke-width="2"/>',
                '<path d="M-24,-34 Q0,-22 24,-34" fill="none" stroke="#F59E0B" stroke-width="4"/>',
                '<circle cx="0" cy="-74" r="22" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M-16,-92 Q0,-106 16,-92" fill="none" stroke="#60A5FA" stroke-width="4" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-76" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-76" r="2.4" fill="#2B2D42"/>',
                '<path d="M-6,-66 Q0,-60 6,-66" fill="none" stroke="#15803D" stroke-width="1.8" stroke-linecap="round"/>',
            ]
        )
    elif kind == "jingwei_bird":
        # Determined colorful little mythic bird carrying a bright pebble
        out.extend(
            [
                '<ellipse cx="0" cy="-32" rx="26" ry="20" fill="#DBEAFE" stroke="#2563EB" stroke-width="2"/>',
                '<path d="M-26,-34 Q-44,-48 -36,-22 Q-28,-22 -24,-28 Z" fill="#93C5FD" stroke="#2563EB" stroke-width="1.6"/>',
                '<path d="M26,-34 Q44,-48 36,-22 Q28,-22 24,-28 Z" fill="#93C5FD" stroke="#2563EB" stroke-width="1.6"/>',
                '<circle cx="0" cy="-60" r="18" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>',
                '<polygon points="0,-54 14,-50 0,-46" fill="#F59E0B" stroke="#B45309" stroke-width="1.4"/>',
                '<circle cx="19" cy="-49" r="5" fill="#F472B6" stroke="#BE185D" stroke-width="1.3"/>',
                '<circle cx="-6" cy="-62" r="2.3" fill="#2B2D42"/>',
                '<circle cx="6" cy="-62" r="2.3" fill="#2B2D42"/>',
            ]
        )
    elif kind == "little_fox":
        # Cute fairytale orange fox friend
        out.extend(
            [
                '<ellipse cx="26" cy="-16" rx="18" ry="9" fill="#FDBA74" stroke="#C2410C" stroke-width="1.8"/>',
                '<ellipse cx="0" cy="-26" rx="24" ry="24" fill="#FED7AA" stroke="#C2410C" stroke-width="2"/>',
                '<circle cx="0" cy="-60" r="19" fill="#FED7AA" stroke="#C2410C" stroke-width="2"/>',
                '<polygon points="-16,-74 -20,-94 -4,-78" fill="#FB923C" stroke="#C2410C" stroke-width="1.6"/>',
                '<polygon points="16,-74 20,-94 4,-78" fill="#FB923C" stroke="#C2410C" stroke-width="1.6"/>',
                '<circle cx="-6" cy="-62" r="2.3" fill="#2B2D42"/>',
                '<circle cx="6" cy="-62" r="2.3" fill="#2B2D42"/>',
                '<circle cx="0" cy="-54" r="2.6" fill="#2B2D42"/>',
            ]
        )
    elif kind == "snowman":
        # Cheerful little fairytale snowman with carrot nose & blue scarf
        out.extend(
            [
                '<circle cx="0" cy="-22" r="24" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<circle cx="0" cy="-58" r="18" fill="#FFFFFF" stroke="#60A5FA" stroke-width="2"/>',
                '<rect x="-16" y="-43" width="32" height="7" rx="3.5" fill="#93C5FD" stroke="#2563EB" stroke-width="1.3"/>',
                '<polygon points="0,-58 14,-54 0,-51" fill="#F97316" stroke="#C2410C" stroke-width="1.2"/>',
                '<circle cx="-6" cy="-62" r="2.2" fill="#2B2D42"/>',
                '<circle cx="6" cy="-62" r="2.2" fill="#2B2D42"/>',
                '<circle cx="0" cy="-26" r="2.5" fill="#2B2D42"/>',
                '<circle cx="0" cy="-14" r="2.5" fill="#2B2D42"/>',
            ]
        )
    elif kind == "ocean_girl":
        # Brave island navigator girl with hibiscus flower & shell necklace
        out.extend(
            [
                '<path d="M-24,-2 L-18,-48 L18,-48 L24,-2 Z" fill="#FED7AA" stroke="#C2410C" stroke-width="2"/>',
                '<rect x="-19" y="-22" width="38" height="8" rx="3" fill="#FB7185" stroke="#BE185D" stroke-width="1.2"/>',
                '<circle cx="0" cy="-66" r="20" fill="#FDE68A" stroke="#92400E" stroke-width="2"/>',
                '<path d="M-22,-66 Q-20,-90 0,-88 Q20,-90 22,-66" fill="#3B2F2F" stroke="#2B2D42" stroke-width="1.6"/>',
                '<circle cx="16" cy="-78" r="7" fill="#FDA4AF" stroke="#BE185D" stroke-width="1.3"/>',
                '<circle cx="-6" cy="-68" r="2.3" fill="#2B2D42"/>',
                '<circle cx="6" cy="-68" r="2.3" fill="#2B2D42"/>',
                '<path d="M-6,-58 Q0,-52 6,-58" fill="none" stroke="#BE185D" stroke-width="1.7" stroke-linecap="round"/>',
            ]
        )
    elif kind == "lion_cub":
        # Cute golden savanna lion cub with fluffy star mane
        out.extend(
            [
                '<ellipse cx="0" cy="-26" rx="25" ry="24" fill="#FDE68A" stroke="#B45309" stroke-width="2"/>',
                '<circle cx="0" cy="-62" r="25" fill="#FDBA74" stroke="#C2410C" stroke-width="1.8" stroke-dasharray="5,3"/>',
                '<circle cx="0" cy="-62" r="19" fill="#FEF3C7" stroke="#B45309" stroke-width="2"/>',
                '<circle cx="-15" cy="-78" r="6.5" fill="#FDE68A" stroke="#B45309" stroke-width="1.6"/>',
                '<circle cx="15" cy="-78" r="6.5" fill="#FDE68A" stroke="#B45309" stroke-width="1.6"/>',
                '<circle cx="-6" cy="-64" r="2.3" fill="#2B2D42"/>',
                '<circle cx="6" cy="-64" r="2.3" fill="#2B2D42"/>',
                '<polygon points="-4,-57 4,-57 0,-53" fill="#92400E"/>',
            ]
        )
    elif kind == "red_panda":
        # Fluffy smiling red panda friend with striped tail
        out.extend(
            [
                '<ellipse cx="28" cy="-16" rx="18" ry="10" fill="#FB923C" stroke="#9A3412" stroke-width="1.8"/>',
                '<ellipse cx="0" cy="-26" rx="26" ry="25" fill="#FDBA74" stroke="#9A3412" stroke-width="2"/>',
                '<circle cx="0" cy="-62" r="20" fill="#FB923C" stroke="#9A3412" stroke-width="2"/>',
                '<circle cx="-15" cy="-78" r="7" fill="#FFF7ED" stroke="#9A3412" stroke-width="1.6"/>',
                '<circle cx="15" cy="-78" r="7" fill="#FFF7ED" stroke="#9A3412" stroke-width="1.6"/>',
                '<ellipse cx="0" cy="-56" rx="11" ry="7" fill="#FFF7ED"/>',
                '<circle cx="-7" cy="-64" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-64" r="2.4" fill="#2B2D42"/>',
                '<circle cx="0" cy="-58" r="2.5" fill="#2B2D42"/>',
            ]
        )
    elif kind == "flying_elephant":
        # Adorable big-eared baby elephant with star circus hat
        out.extend(
            [
                '<ellipse cx="-26" cy="-58" rx="17" ry="21" fill="#E2E8F0" stroke="#475569" stroke-width="1.8"/>',
                '<ellipse cx="26" cy="-58" rx="17" ry="21" fill="#E2E8F0" stroke="#475569" stroke-width="1.8"/>',
                '<ellipse cx="0" cy="-26" rx="25" ry="24" fill="#CBD5E1" stroke="#475569" stroke-width="2"/>',
                '<circle cx="0" cy="-60" r="19" fill="#CBD5E1" stroke="#475569" stroke-width="2"/>',
                '<polygon points="-10,-77 10,-77 0,-94" fill="#FDE047" stroke="#B45309" stroke-width="1.5"/>',
                '<path d="M0,-54 Q12,-46 6,-36" fill="none" stroke="#475569" stroke-width="5" stroke-linecap="round"/>',
                '<circle cx="-7" cy="-63" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-63" r="2.3" fill="#2B2D42"/>',
            ]
        )
    elif kind == "teacup":
        # Enchanted dancing porcelain teacup with rosy cheeks
        out.extend(
            [
                '<ellipse cx="0" cy="-4" rx="28" ry="7" fill="#FEF3C7" stroke="#D97706" stroke-width="1.8"/>',
                '<path d="M-22,-54 L22,-54 L16,-8 L-16,-8 Z" fill="#FFFFFF" stroke="#D97706" stroke-width="2"/>',
                '<path d="M20,-44 Q34,-44 34,-30 Q34,-18 18,-18" fill="none" stroke="#D97706" stroke-width="3.2"/>',
                '<line x1="-20" y1="-46" x2="20" y2="-46" stroke="#F472B6" stroke-width="3"/>',
                '<circle cx="-7" cy="-32" r="2.3" fill="#2B2D42"/>',
                '<circle cx="7" cy="-32" r="2.3" fill="#2B2D42"/>',
                '<path d="M-5,-23 Q0,-18 5,-23" fill="none" stroke="#BE185D" stroke-width="1.7" stroke-linecap="round"/>',
            ]
        )
    elif kind == "dad":
        # Warm smiling Dad with glasses & storybook / star badge
        out.extend(
            [
                '<path d="M-26,-2 L-20,-52 L20,-52 L26,-2 Z" fill="#DBEAFE" stroke="#1D4ED8" stroke-width="2"/>',
                '<circle cx="0" cy="-70" r="20" fill="#FFF3E0" stroke="#2B2D42" stroke-width="2"/>',
                '<path d="M-20,-74 Q-16,-94 0,-92 Q16,-94 20,-74 Z" fill="#2B2D42"/>',
                '<circle cx="-7" cy="-70" r="5" fill="none" stroke="#2B2D42" stroke-width="1.5"/>',
                '<circle cx="7" cy="-70" r="5" fill="none" stroke="#2B2D42" stroke-width="1.5"/>',
                '<line x1="-2" y1="-70" x2="2" y2="-70" stroke="#2B2D42" stroke-width="1.4"/>',
                '<path d="M-6,-60 Q0,-54 6,-60" fill="none" stroke="#C85A32" stroke-width="1.8" stroke-linecap="round"/>',
            ]
        )
    else:  # bear_pudding or zodiac_trio
        out.extend(
            [
                '<ellipse cx="0" cy="-28" rx="26" ry="26" fill="#FDE68A" stroke="#92400E" stroke-width="2"/>',
                '<circle cx="0" cy="-64" r="20" fill="#FDE68A" stroke="#92400E" stroke-width="2"/>',
                '<circle cx="-17" cy="-80" r="7.5" fill="#FDE68A" stroke="#92400E" stroke-width="1.8"/>',
                '<circle cx="17" cy="-80" r="7.5" fill="#FDE68A" stroke="#92400E" stroke-width="1.8"/>',
                '<circle cx="-7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<circle cx="7" cy="-66" r="2.4" fill="#2B2D42"/>',
                '<ellipse cx="0" cy="-58" rx="6" ry="4.5" fill="#FEF3C7"/>',
                '<circle cx="0" cy="-59" r="2.2" fill="#78350F"/>',
                # Cute scarf
                '<rect x="-18" y="-46" width="36" height="8" rx="4" fill="#F87171" stroke="#991B1B" stroke-width="1.3"/>',
            ]
        )

    if label:
        lw = max(56, _text_w(label, 12.5) + 18)
        out.append(
            f'<rect x="{_f1(-lw / 2)}" y="12" width="{_f1(lw)}" height="22" rx="11" '
            f'fill="#FFFFFF" stroke="{PAPER_BORDER}" stroke-width="1.4"/>'
        )
        out.append(
            f'<text x="0" y="27.5" text-anchor="middle" font-family="{FONT_HAND}" '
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
