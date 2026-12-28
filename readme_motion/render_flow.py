"""Animated flow-diagram SVG renderer (pure CSS animation, no scripts)."""

from __future__ import annotations

from typing import List, Tuple

from .icons import icon_markup
from .layout import (
    CHIP_TEXT_PAD,
    ITEM_H,
    ITEM_TEXT_MAX,
    ITEM_Y0,
    NODE_TAG_MAX,
    NODE_TITLE_MAX,
    FlowLayout,
    fit_text,
    layout_flow,
)
from .model import FlowDiagram
from .theme import Theme, _mix, accent_title, tone_pair

MIN_PACKET_DISTANCE = 16.0


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fmt(value: float) -> str:
    return ("%.2f" % value).rstrip("0").rstrip(".")


def render_flow(diagram: FlowDiagram, theme: Theme) -> str:
    layout = layout_flow(diagram)
    accent = diagram.accent or "#38bdf8"
    accent_soft = accent_title(theme, diagram.accent)
    body: List[str] = []
    defs: List[str] = []
    packet_rules: List[str] = []
    packet_id = 0

    dash_fwd = max(0.35, 1.4 / diagram.speed)
    dash_bi = max(0.28, 1.0 / diagram.speed)
    packet_dur = max(0.5, 2.2 / diagram.speed)
    packet_delay = 1.1 / diagram.speed

    # background + frame -----------------------------------------------------
    body.append(
        '<rect x="0" y="0" width="%s" height="%s" rx="16" fill="url(#rmBg)"/>'
        % (fmt(layout.width), fmt(layout.height))
    )
    body.append(
        '<rect x="0.5" y="0.5" width="%s" height="%s" rx="15.5" fill="none" '
        'stroke="%s" stroke-opacity="%s"/>'
        % (fmt(layout.width - 1), fmt(layout.height - 1), theme.border, theme.border_op)
    )

    # tunnel band ------------------------------------------------------------
    if layout.gutters:
        gx0 = layout.gutters[0].x
        gx1 = layout.gutters[-1].x + layout.gutters[-1].w
        band_top = 12.0
        band_bottom = layout.height - (26.0 if diagram.footer else 20.0)
        body.append(
            '<rect x="%s" y="%s" width="%s" height="%s" rx="14" fill="%s" '
            'fill-opacity="%s" stroke="%s" stroke-opacity="0.26" stroke-dasharray="4 4"/>'
            % (
                fmt(gx0 - 8),
                fmt(band_top),
                fmt(gx1 - gx0 + 16),
                fmt(band_bottom - band_top),
                theme.gutter_fill,
                theme.gutter_op,
                accent,
            )
        )
        if diagram.band:
            band_text = fit_text(diagram.band, gx1 - gx0 + 16 - 20, 13.5)
            body.append(
                '<text x="%s" y="%s" text-anchor="middle" class="sans" font-size="13.5" '
                'font-weight="650" fill="%s">%s</text>'
                % (fmt((gx0 + gx1) / 2), fmt(band_top + 25), accent_soft, esc(band_text))
            )

    # nodes ------------------------------------------------------------------
    for box in layout.nodes:
        node = box.node
        body.append(
            '<rect x="%s" y="%s" width="%s" height="%s" rx="13" fill="%s" '
            'stroke="%s" stroke-opacity="%s"/>'
            % (fmt(box.x), fmt(box.y), fmt(box.w), fmt(box.h), theme.surface, theme.border, theme.border_op)
        )
        body.append(
            '<g transform="translate(%s %s)">%s</g>'
            % (fmt(box.x + 16), fmt(box.y + 16), icon_markup(node.icon, accent_soft, accent))
        )
        body.append(
            '<text x="%s" y="%s" class="sans" font-size="15" font-weight="650" '
            'fill="%s">%s</text>'
            % (
                fmt(box.x + 58),
                fmt(box.y + 30),
                theme.text,
                esc(fit_text(node.title, NODE_TITLE_MAX, 15.0)),
            )
        )
        if node.tag:
            body.append(
                '<text x="%s" y="%s" class="sans" font-size="11.5" font-weight="500" '
                'fill="%s">%s</text>'
                % (
                    fmt(box.x + 58),
                    fmt(box.y + 48),
                    accent_tag(theme, diagram.accent),
                    esc(fit_text(node.tag, NODE_TAG_MAX, 11.5)),
                )
            )
        for index, item in enumerate(node.items):
            top = box.y + ITEM_Y0 + index * (ITEM_H + 10)
            body.append(
                '<rect x="%s" y="%s" width="%s" height="%s" rx="8" fill="%s" fill-opacity="%s"/>'
                % (fmt(box.x + 16), fmt(top), fmt(box.w - 32), fmt(ITEM_H), theme.item_fill, theme.item_op)
            )
            body.append(
                '<text x="%s" y="%s" text-anchor="middle" class="sans" font-size="12.5" '
                'font-weight="500" fill="%s">%s</text>'
                % (
                    fmt(box.x + box.w / 2),
                    fmt(top + 24),
                    theme.text,
                    esc(fit_text(item, ITEM_TEXT_MAX, 12.5)),
                )
            )

    # links ------------------------------------------------------------------
    for index, chip in enumerate(layout.chips):
        link = chip.link
        left_box, right_box, arrow_left, arrow_right = sides(chip)
        c_from, c_to = tone_pair(theme, link.tone, diagram.accent)
        grad_id = "rmL%d" % index
        x_start = left_box.right
        x_end = right_box.x
        defs.append(
            '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%s" y1="0" x2="%s" '
            'y2="0"><stop offset="0%%" stop-color="%s"/><stop offset="100%%" stop-color="%s"/>'
            "</linearGradient>" % (grad_id, fmt(x_start), fmt(x_end), c_from, c_to)
        )
        flow_class = "flow-bi" if link.style == "bi" else "flow-fwd"
        duration = dash_bi if link.style == "bi" else dash_fwd
        stroke_w = "2.4" if link.tone in ("media", "accent") else "2"
        anchor_left = min(max(chip.cy, left_box.y + 14), left_box.y + left_box.h - 14)
        anchor_right = min(max(chip.cy, right_box.y + 14), right_box.y + right_box.h - 14)

        for side in ("left", "right"):
            if side == "left":
                x0, x1, anchor, node_edge = x_start, chip.x, anchor_left, left_box.right
            else:
                x0, x1, anchor, node_edge = chip.right, x_end, anchor_right, right_box.x
            straight = abs(anchor - chip.cy) < 1.0
            if straight:
                element = (
                    '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="url(#%s)" '
                    'stroke-width="%s" class="%s" style="animation-duration:%ss"/>'
                    % (fmt(x0), fmt(chip.cy), fmt(x1), fmt(chip.cy), grad_id, stroke_w, flow_class, fmt(duration))
                )
            else:
                elbow = chip.x - 16.0 if side == "left" else chip.right + 16.0
                element = (
                    '<path d="M%s %s H%s V%s H%s" fill="none" stroke="url(#%s)" '
                    'stroke-width="%s" class="%s" style="animation-duration:%ss"/>'
                    % (fmt(node_edge), fmt(anchor), fmt(elbow), fmt(chip.cy), fmt(x1), grad_id, stroke_w,
                       flow_class, fmt(duration))
                )
            body.append(element)

            distance = x1 - x0
            if link.packets and straight and distance > MIN_PACKET_DISTANCE:
                packet_id += 1
                name = "rmPk%d" % packet_id
                delay = 0.0 if side == "left" else packet_delay
                color = c_from if side == "left" else c_to
                body.append(
                    '<circle class="pkt" cx="%s" cy="%s" r="2.6" fill="%s" opacity="0" '
                    'style="animation:rmPk%d %ss ease-in-out %ss infinite"/>'
                    % (fmt(x0), fmt(chip.cy), color, packet_id, fmt(packet_dur), fmt(delay))
                )
                packet_rules.append(
                    "@keyframes rmPk%d{0%%{transform:translateX(0);opacity:0}"
                    "10%%{opacity:1}90%%{opacity:1}100%%{transform:translateX(%spx);opacity:0}}"
                    % (packet_id, fmt(distance))
                )

        if arrow_left:
            body.append(
                '<polygon points="%s,%s %s,%s %s,%s" fill="%s"/>'
                % (fmt(x_start - 8), fmt(chip.cy), fmt(x_start), fmt(chip.cy - 4.6),
                   fmt(x_start), fmt(chip.cy + 4.6), c_from)
            )
        if arrow_right:
            body.append(
                '<polygon points="%s,%s %s,%s %s,%s" fill="%s"/>'
                % (fmt(x_end + 8), fmt(chip.cy), fmt(x_end), fmt(chip.cy - 4.6),
                   fmt(x_end), fmt(chip.cy + 4.6), c_to)
            )

        body.append(
            '<rect x="%s" y="%s" width="%s" height="%s" rx="10" fill="%s" stroke="%s" '
            'stroke-opacity="0.42"/>'
            % (fmt(chip.x), fmt(chip.y), fmt(chip.w), fmt(chip.h), theme.chip_inner,
               c_to if link.tone == "accent" else c_from)
        )
        title_y = chip.y + (21 if link.sub else 24)
        chip_text_max = chip.w - CHIP_TEXT_PAD
        body.append(
            '<text x="%s" y="%s" text-anchor="middle" class="sans" font-size="13" '
            'font-weight="650" fill="%s">%s</text>'
            % (
                fmt(chip.x + chip.w / 2),
                fmt(title_y),
                theme.text,
                esc(fit_text(link.label, chip_text_max, 13.0)),
            )
        )
        if link.sub:
            body.append(
                '<text x="%s" y="%s" text-anchor="middle" class="mono" font-size="11.5" '
                'fill="%s">%s</text>'
                % (
                    fmt(chip.x + chip.w / 2),
                    fmt(chip.y + 40),
                    sub_color(theme, link.tone, diagram.accent),
                    esc(fit_text(link.sub, chip_text_max, 11.5, mono=True)),
                )
            )

    if diagram.footer:
        body.append(
            '<text x="%s" y="%s" text-anchor="middle" class="sans" font-size="11" fill="%s">%s</text>'
            % (
                fmt(layout.width / 2),
                fmt(layout.height - 12),
                theme.muted,
                esc(fit_text(diagram.footer, layout.width - 24, 11.0)),
            )
        )

    style = [
        ".sans{font-family:%s}" % theme.font_sans,
        ".mono{font-family:%s}" % theme.font_mono,
        ".flow-fwd{stroke-dasharray:6 6;animation:rmDash %ss linear infinite}" % fmt(dash_fwd),
        ".flow-bi{stroke-dasharray:7 5;animation:rmDash %ss linear infinite}" % fmt(dash_bi),
        "@keyframes rmDash{from{stroke-dashoffset:24}to{stroke-dashoffset:0}}",
    ]
    style.extend(packet_rules)
    style.append(
        "@media (prefers-reduced-motion: reduce){.flow-fwd,.flow-bi,.pkt{animation:none!important}"
        ".pkt{opacity:0!important}}"
    )

    return document(diagram, theme, layout.width, layout.height, defs, style, body)


def sides(chip) -> Tuple[object, object, bool, bool]:
    """Return (left_box, right_box, arrow_at_left, arrow_at_right)."""
    src_on_right = chip.src.x > chip.dst.x
    left_box = chip.dst if src_on_right else chip.src
    right_box = chip.src if src_on_right else chip.dst
    style = chip.link.style
    dst_on_right = not src_on_right
    if style == "bi":
        return left_box, right_box, True, True
    if style == "fwd":
        return left_box, right_box, not dst_on_right, dst_on_right
    return left_box, right_box, dst_on_right, not dst_on_right


def accent_tag(theme: Theme, accent) -> str:
    base = accent or "#38bdf8"
    return _mix(base, "#ffffff", 0.15) if theme.name == "dark" else _mix(base, "#0f172a", 0.3)


def sub_color(theme: Theme, tone: str, accent) -> str:
    _, c_to = tone_pair(theme, tone, accent)
    return _mix(c_to, "#ffffff", 0.1) if theme.name == "dark" else _mix(c_to, "#0f172a", 0.2)


def document(diagram, theme: Theme, width: float, height: float, defs, style, body) -> str:
    alt = diagram.desc or diagram.title
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s" '
        'role="img" aria-label="%s">' % (fmt(width), fmt(height), fmt(width), fmt(height), esc(alt)),
        "  <title>%s</title>" % esc(diagram.title),
        "  <desc>%s</desc>" % esc(alt),
        "  <defs>",
        "    <style>",
    ]
    lines.extend("      " + rule for rule in style)
    lines.append("    </style>")
    lines.append(
        '    <linearGradient id="rmBg" x1="0%%" y1="0%%" x2="100%%" y2="100%%">'
        '<stop offset="0%%" stop-color="%s"/><stop offset="100%%" stop-color="%s"/>'
        "</linearGradient>" % (theme.bg_a, theme.bg_b)
    )
    lines.extend("    " + d for d in defs)
    lines.append("  </defs>")
    lines.append("")
    lines.extend("  " + b for b in body)
    lines.append("</svg>")
    return "\n".join(lines) + "\n"
