"""Theme tokens: one restrained dark and light palette, plus link tones."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from .model import SpecError


@dataclass(frozen=True)
class Theme:
    name: str
    bg_a: str
    bg_b: str
    surface: str
    border: str
    border_op: str
    item_fill: str
    item_op: str
    text: str
    muted: str
    gutter_fill: str
    gutter_op: str
    chip_inner: str
    grid: str
    font_sans: str
    font_mono: str


SANS = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Inter, sans-serif'
MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace'

DARK = Theme(
    name="dark",
    bg_a="#0b0d13",
    bg_b="#111622",
    surface="#171b26",
    border="#ffffff",
    border_op="0.12",
    item_fill="#ffffff",
    item_op="0.06",
    text="#f4f4f5",
    muted="#9ca3af",
    gutter_fill="#0f1420",
    gutter_op="0.70",
    chip_inner="#151b29",
    grid="#ffffff",
    font_sans=SANS,
    font_mono=MONO,
)

LIGHT = Theme(
    name="light",
    bg_a="#ffffff",
    bg_b="#f4f7fb",
    surface="#ffffff",
    border="#0f172a",
    border_op="0.12",
    item_fill="#0f172a",
    item_op="0.045",
    text="#0f172a",
    muted="#5b6678",
    gutter_fill="#eef3fa",
    gutter_op="0.85",
    chip_inner="#f6f9fe",
    grid="#0f172a",
    font_sans=SANS,
    font_mono=MONO,
)

THEMES: Dict[str, Theme] = {"dark": DARK, "light": LIGHT}

# (start, end) colors for animated link gradients, per theme.
_TONES_DARK: Dict[str, Tuple[str, str]] = {
    "media": ("#22c55e", "#3b82f6"),
    "signal": ("#60a5fa", "#818cf8"),
    "muted": ("#94a3b8", "#64748b"),
}
_TONES_LIGHT: Dict[str, Tuple[str, str]] = {
    "media": ("#16a34a", "#2563eb"),
    "signal": ("#2563eb", "#4f46e5"),
    "muted": ("#94a3b8", "#64748b"),
}


def tone_pair(theme: Theme, tone: str, accent: Optional[str]) -> Tuple[str, str]:
    if tone == "accent":
        if not accent:
            accent = "#38bdf8"
        return accent, accent
    table = _TONES_DARK if theme.name == "dark" else _TONES_LIGHT
    if tone not in table:
        raise SpecError(
            "unknown tone %r (use: media, signal, accent, muted)" % tone
        )
    return table[tone]


def accent_title(theme: Theme, accent: Optional[str]) -> str:
    """Tone the tunnel caption slightly toward the accent, readable on both grounds."""
    if not accent:
        accent = "#38bdf8"
    if theme.name == "dark":
        return _mix(accent, "#ffffff", 0.35)
    return _mix(accent, "#0f172a", 0.35)


def _mix(a: str, b: str, t: float) -> str:
    ar, ag, ab = _rgb(a)
    br, bg, bb = _rgb(b)
    r = round(ar + (br - ar) * t)
    g = round(ag + (bg - ag) * t)
    bl = round(ab + (bb - ab) * t)
    return "#%02x%02x%02x" % (r, g, bl)


def _rgb(value: str) -> Tuple[int, int, int]:
    value = value.strip()
    if not value.startswith("#") or len(value) not in (4, 7):
        raise SpecError("expected hex color, got %r" % value)
    if len(value) == 4:
        value = "#" + "".join(c * 2 for c in value[1:])
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
