"""Render dispatch, file naming and README embed snippets."""

from __future__ import annotations

import os
from typing import List, Optional, Tuple

from .model import ChartDiagram, Diagram, FlowDiagram, SpecError
from .render_chart import render_chart
from .render_flow import esc, render_flow
from .theme import THEMES, Theme


def render(diagram: Diagram, theme: Theme) -> str:
    if isinstance(diagram, FlowDiagram):
        return render_flow(diagram, theme)
    if isinstance(diagram, ChartDiagram):
        return render_chart(diagram, theme)
    raise SpecError("unsupported diagram kind: %r" % diagram.kind)


def svg_width(svg: str) -> int:
    marker = 'width="'
    start = svg.find(marker)
    if start < 0:
        return 900
    start += len(marker)
    end = svg.find('"', start)
    try:
        return int(round(float(svg[start:end])))
    except ValueError:
        return 900


def theme_names(requested: str) -> List[str]:
    if requested == "both":
        return ["dark", "light"]
    if requested not in THEMES:
        raise SpecError("unknown theme %r (dark, light, both)" % requested)
    return [requested]


def output_paths(outdir: str, stem: str, themes: List[str]) -> List[Tuple[str, str]]:
    return [(t, os.path.join(outdir, "%s-%s.svg" % (stem, t))) for t in themes]


def write_svgs(diagram: Diagram, outdir: str, requested: str = "both") -> List[Tuple[str, str]]:
    os.makedirs(outdir, exist_ok=True)
    written: List[Tuple[str, str]] = []
    for theme_name in theme_names(requested):
        svg = render(diagram, THEMES[theme_name])
        path = os.path.join(outdir, "%s-%s.svg" % (diagram.name, theme_name))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(svg)
        written.append((theme_name, path))
    return written


def worst_case_width(diagram: Diagram) -> int:
    return svg_width(render(diagram, THEMES["dark"]))


def alt_text(diagram: Diagram, override: Optional[str] = None) -> str:
    if override:
        return override
    if diagram.desc:
        return diagram.desc
    return diagram.title


def snippet_html(
    stem: str,
    outdir: str,
    width: int,
    alt: str,
    themes: List[str],
    root: str = ".",
    indent: str = "",
) -> str:
    """Return a GitHub-safe HTML block that swaps dark/light SVGs."""
    reldir = os.path.relpath(outdir, root).replace(os.sep, "/")
    rel = lambda name: os.path.join(reldir, "%s-%s.svg" % (stem, name)).replace(os.sep, "/")
    if themes == ["dark", "light"]:
        dark, light = rel("dark"), rel("light")
        return (
            '%s<picture>\n'
            '%s  <source media="(prefers-color-scheme: dark)" srcset="%s" />\n'
            '%s  <source media="(prefers-color-scheme: light)" srcset="%s" />\n'
            '%s  <img src="%s" width="%d" alt="%s" />\n'
            "%s</picture>"
            % (indent, indent, esc_attr(dark), indent, esc_attr(light), indent, esc_attr(dark), width, esc_attr(alt), indent)
        )
    only = themes[0]
    src = rel(only)
    return '%s<img src="%s" width="%d" alt="%s" />' % (indent, esc_attr(src), width, esc_attr(alt))


def esc_attr(text: str) -> str:
    return esc(text)
