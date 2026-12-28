"""Animated horizontal bar chart SVG renderer."""

from __future__ import annotations

from typing import List

from .model import ChartDiagram
from .render_flow import document, esc, fmt
from .theme import Theme, _mix, tone_pair

WIDTH = 820.0
PAD = 24.0
HEADER = 58.0
ROW_H = 44.0
ROW_GAP = 12.0
BAR_H = 22.0
BAR_X0 = 210.0
VALUE_W = 96.0


def render_chart(diagram: ChartDiagram, theme: Theme) -> str:
    accent = diagram.accent or "#38bdf8"
    n = len(diagram.rows)
    footer_pad = 26.0 if diagram.footer else 0.0
    height = HEADER + n * (ROW_H + ROW_GAP) - ROW_GAP + PAD + footer_pad
    bar_area = WIDTH - VALUE_W - BAR_X0 - PAD
    top_value = diagram.max_value or max([r.value for r in diagram.rows] + [0.0001]) * 1.08

    body: List[str] = []
    defs: List[str] = []
    style: List[str] = [
        ".sans{font-family:%s}" % theme.font_sans,
        ".mono{font-family:%s}" % theme.font_mono,
        ".bar{transform-box:fill-box;transform-origin:left center;"
        "animation:rmGrow .95s cubic-bezier(.2,.7,.2,1) both}",
        "@keyframes rmGrow{from{transform:scaleX(0)}to{transform:scaleX(1)}}",
        "@media (prefers-reduced-motion: reduce){.bar{animation:none!important}}",
    ]

    body.append(
        '<rect x="0" y="0" width="%s" height="%s" rx="16" fill="url(#rmBg)"/>'
        % (fmt(WIDTH), fmt(height))
    )
    body.append(
        '<rect x="0.5" y="0.5" width="%s" height="%s" rx="15.5" fill="none" stroke="%s" '
        'stroke-opacity="%s"/>' % (fmt(WIDTH - 1), fmt(height - 1), theme.border, theme.border_op)
    )

    body.append(
        '<text x="%s" y="%s" class="sans" font-size="15" font-weight="650" fill="%s">%s</text>'
        % (fmt(PAD), fmt(34), theme.text, esc(diagram.title))
    )
    if diagram.unit:
        body.append(
            '<text x="%s" y="%s" text-anchor="end" class="mono" font-size="11.5" fill="%s">%s</text>'
            % (fmt(WIDTH - PAD), fmt(34), theme.muted, esc(diagram.unit))
        )

    # grid
    for frac in (0.25, 0.5, 0.75, 1.0):
        gx = BAR_X0 + bar_area * frac
        body.append(
            '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-opacity="0.10" '
            'stroke-dasharray="3 4"/>'
            % (fmt(gx), fmt(HEADER - 8), fmt(gx), fmt(height - PAD - footer_pad), theme.grid)
        )

    for index, row in enumerate(diagram.rows):
        top = HEADER + index * (ROW_H + ROW_GAP)
        mid = top + ROW_H / 2
        c_from, c_to = tone_pair(theme, row.tone, diagram.accent)
        if c_from == c_to:
            c_to = (
                _mix(c_from, "#ffffff", 0.35)
                if theme.name == "dark"
                else _mix(c_from, "#0f172a", 0.28)
            )
        grad_id = "rmBar%d" % index
        defs.append(
            '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%s" y1="0" x2="%s" '
            'y2="0"><stop offset="0%%" stop-color="%s"/><stop offset="100%%" '
            'stop-color="%s"/></linearGradient>' % (grad_id, fmt(BAR_X0), fmt(BAR_X0 + bar_area), c_from, c_to)
        )
        bar_w = max(2.0, bar_area * (row.value / top_value)) if top_value > 0 else 2.0

        body.append(
            '<text x="%s" y="%s" class="sans" font-size="12.5" font-weight="550" fill="%s">%s</text>'
            % (fmt(PAD), fmt(mid + (1 if row.note else -3)), theme.text, esc(row.label))
        )
        if row.note:
            body.append(
                '<text x="%s" y="%s" class="sans" font-size="10.5" fill="%s">%s</text>'
                % (fmt(PAD), fmt(mid + 13), theme.muted, esc(row.note))
            )
        body.append(
            '<rect x="%s" y="%s" width="%s" height="%s" rx="6" fill="%s" fill-opacity="%s"/>'
            % (fmt(BAR_X0), fmt(mid - BAR_H / 2), fmt(bar_area), fmt(BAR_H), theme.item_fill, theme.item_op)
        )
        body.append(
            '<rect class="bar" x="%s" y="%s" width="%s" height="%s" rx="6" fill="url(#%s)" '
            'style="animation-delay:%ss"/>'
            % (fmt(BAR_X0), fmt(mid - BAR_H / 2), fmt(bar_w), fmt(BAR_H), grad_id, fmt(0.06 * index))
        )
        display = row.display or ("%g" % row.value)
        body.append(
            '<text x="%s" y="%s" text-anchor="end" class="sans" font-size="12.5" font-weight="650" '
            'fill="%s">%s</text>'
            % (fmt(WIDTH - PAD), fmt(mid + 4.5), theme.text, esc(display))
        )

    if diagram.footer:
        body.append(
            '<text x="%s" y="%s" text-anchor="middle" class="sans" font-size="11" fill="%s">%s</text>'
            % (fmt(WIDTH / 2), fmt(height - 12), theme.muted, esc(diagram.footer))
        )

    return document(diagram, theme, WIDTH, height, defs, style, body)
