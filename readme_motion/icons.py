"""Built-in line icons (24x24, stroked, inheriting currentColor)."""

from __future__ import annotations

from typing import Dict

from .model import SpecError

# Each entry is raw SVG markup using only strokes; no fills, no external refs.
_ICONS: Dict[str, str] = {
    "monitor": '<rect x="3" y="4.5" width="18" height="11.5" rx="2"/>'
    '<path d="M9 20h6M12 16v4"/>',
    "laptop": '<rect x="4" y="5" width="16" height="10" rx="1.8"/>'
    '<path d="M2.5 18.5h19"/>',
    "browser": '<rect x="3" y="4.5" width="18" height="15" rx="2.2"/>'
    '<path d="M3 9.2h18"/><circle cx="6.4" cy="6.9" r=".7" fill="currentColor" stroke="none"/>',
    "globe": '<circle cx="12" cy="12" r="9"/>'
    '<path d="M3.2 12h17.6M12 3c2.4 2.5 3.7 5.6 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.6-3.7-9S9.6 5.5 12 3z"/>',
    "server": '<rect x="4" y="4" width="16" height="6.2" rx="1.6"/>'
    '<rect x="4" y="13.8" width="16" height="6.2" rx="1.6"/>'
    '<path d="M8 7.1h.01M8 16.9h.01" stroke-width="2"/>',
    "shield": '<path d="M12 3.2l7 2.8v5.4c0 4.3-2.8 7.9-7 9.4-4.2-1.5-7-5.1-7-9.4V6z"/>'
    '<path d="M9.2 12.1l2 2 3.6-4"/>',
    "cloud": '<path d="M7.2 18.4h9.9a3.9 3.9 0 00.4-7.8 5.4 5.4 0 00-10.3 1.6 3.6 3.6 0 000 6.2z"/>',
    "phone": '<rect x="7.5" y="2.8" width="9" height="18.4" rx="2.2"/>'
    '<path d="M11 18.4h2"/>',
    "cpu": '<rect x="7" y="7" width="10" height="10" rx="2"/>'
    '<path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    "database": '<ellipse cx="12" cy="6.2" rx="7.4" ry="3"/>'
    '<path d="M4.6 6.2v11.6c0 1.6 3.3 3 7.4 3s7.4-1.4 7.4-3V6.2"/>'
    '<path d="M4.6 12c0 1.6 3.3 3 7.4 3s7.4-1.4 7.4-3"/>',
    "terminal": '<rect x="3.5" y="4.5" width="17" height="15" rx="2.2"/>'
    '<path d="M7.6 10l2.6 2.4-2.6 2.4M13.2 15h3.4"/>',
    "key": '<circle cx="8.4" cy="15.4" r="3.6"/><path d="M11 13l8-8 2.2 2.2-1.8 1.8 1.6 1.6-2.2 2.2-1.6-1.6-2.2 2.2"/>',
    "wifi": '<path d="M3.5 9.4a12.4 12.4 0 0117 0M6.6 12.7a8 8 0 0110.8 0M9.6 16a3.7 3.7 0 014.8 0"/>'
    '<circle cx="12" cy="19.1" r=".9" fill="currentColor" stroke="none"/>',
    "bolt": '<path d="M13.4 2.8L6 13.2h4.8l-1 8 7.6-10.6h-5z"/>',
    "box": '<path d="M12 3.2l8 4.2v9.2l-8 4.2-8-4.2V7.4z"/><path d="M4 7.4l8 4.2 8-4.2M12 11.6v9.2"/>',
    "layers": '<path d="M12 3.6l8.4 4.2-8.4 4.2L3.6 7.8z"/><path d="M3.6 12.4L12 16.6l8.4-4.2M3.6 16.6L12 20.8l8.4-4.2"/>',
    "radio": '<circle cx="12" cy="12" r="2.2"/><path d="M7.4 7.4a6.5 6.5 0 000 9.2M16.6 16.6a6.5 6.5 0 000-9.2M4.4 4.4a10.7 10.7 0 000 15.2M19.6 19.6a10.7 10.7 0 000-15.2"/>',
    "user": '<circle cx="12" cy="8.2" r="3.8"/><path d="M4.6 20.4a7.4 7.4 0 0114.8 0"/>',
    "spark": '<path d="M12 3.2l1.9 5.3 5.3 1.9-5.3 1.9L12 17.6l-1.9-5.3-5.3-1.9 5.3-1.9z"/>',
}

ICON_NAMES = sorted(_ICONS)


def icon_markup(name: str, stroke: str, accent: str) -> str:
    """Return an icon tile: rounded accent square with a 18px line icon inside."""
    if name not in _ICONS:
        raise SpecError(
            "unknown icon %r (available: %s)" % (name, ", ".join(ICON_NAMES))
        )
    return (
        '<rect x="0" y="0" width="32" height="32" rx="8" fill="%s" fill-opacity="0.16"/>'
        '<g transform="translate(7 7) scale(0.75)" fill="none" stroke="%s" '
        'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" '
        'color="%s">%s</g>'
    ) % (accent, stroke, stroke, _ICONS[name])
