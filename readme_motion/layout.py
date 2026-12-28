"""Deterministic layout for flow diagrams: columns, node cards, label chips."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .model import FlowDiagram, Link, Node, SpecError

M = 20.0
NODE_W = 240.0
NODE_GAP = 24.0
ITEM_Y0 = 70.0
ITEM_H = 38.0
ITEM_GAP = 10.0
BOTTOM_PAD = 20.0
MIN_NODE_H = 96.0
CARD_H = 38.0
CARD_H_SUB = 52.0
CARD_GAP = 14.0
CARD_PAD = 28.0
MIN_GUTTER = 216.0
GUTTER_PAD = 28.0
BAND_PAD = 34.0

ELLIPSIS = "\u2026"
NODE_TITLE_MAX = NODE_W - 58.0 - 16.0
NODE_TAG_MAX = NODE_W - 58.0 - 16.0
ITEM_TEXT_MAX = NODE_W - 32.0 - 16.0
CHIP_TEXT_PAD = 20.0


def text_width(text: str, size: float, mono: bool = False) -> float:
    factor = 0.60 if mono else 0.545
    return len(text) * size * factor


def fit_text(text: str, max_width: float, size: float, mono: bool = False) -> str:
    """Trim text to the estimated pixel width, ending in an ellipsis if needed."""
    if max_width <= 0 or text_width(text, size, mono) <= max_width:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if text_width(text[:mid] + ELLIPSIS, size, mono) <= max_width:
            lo = mid
        else:
            hi = mid - 1
    trimmed = text[:lo].rstrip()
    if not trimmed:
        return ""
    return trimmed + ELLIPSIS


def node_height(node: Node) -> float:
    if not node.items:
        return MIN_NODE_H
    used = ITEM_Y0 + len(node.items) * ITEM_H + (len(node.items) - 1) * ITEM_GAP
    return max(MIN_NODE_H, used + BOTTOM_PAD)


def card_size(link: Link) -> Tuple[float, float]:
    title_w = text_width(link.label, 13.0, False)
    sub_w = text_width(link.sub, 11.5, True) if link.sub else 0.0
    width = max(180.0, min(340.0, max(title_w, sub_w) + CARD_PAD))
    height = CARD_H_SUB if link.sub else CARD_H
    return width, height


@dataclass
class NodeBox:
    node: Node
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0

    @property
    def bottom(self) -> float:
        return self.y + self.h


@dataclass
class ChipBox:
    link: Link
    gutter: int
    x: float
    y: float
    w: float
    h: float
    src: NodeBox
    dst: NodeBox

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0


@dataclass
class GutterBox:
    x: float
    y: float
    w: float
    h: float


@dataclass
class FlowLayout:
    width: float
    height: float
    nodes: List[NodeBox] = field(default_factory=list)
    chips: List[ChipBox] = field(default_factory=list)
    gutters: List[GutterBox] = field(default_factory=list)


def _spread(centers: List[float], heights: List[float], lo: float, hi: float) -> List[float]:
    """Pack chips in order without overlap, keeping each near its desired centre."""
    if not centers:
        return []
    tops: List[float] = []
    prev_bottom = lo
    for center, height in zip(centers, heights):
        top = max(center - height / 2.0, prev_bottom)
        tops.append(top)
        prev_bottom = top + height + CARD_GAP
    bottom = tops[-1] + heights[-1]
    if bottom > hi:
        shift = bottom - hi
        tops = [t - shift for t in tops]
    if tops[0] < lo:
        shift = lo - tops[0]
        tops = [t + shift for t in tops]
    return [top + height / 2.0 for top, height in zip(tops, heights)]


def layout_flow(diagram: FlowDiagram) -> FlowLayout:
    by_col: Dict[int, List[Node]] = {}
    for node in diagram.nodes:
        by_col.setdefault(node.col, []).append(node)
    columns = sorted(by_col)
    if columns != list(range(len(columns))):
        raise SpecError(
            "node columns must be contiguous from 0; got %s" % columns
        )
    ncols = len(columns)

    col_heights = {}
    for col, nodes in by_col.items():
        total = sum(node_height(n) for n in nodes) + NODE_GAP * (len(nodes) - 1)
        col_heights[col] = total

    # Links are drawn between adjacent columns; a reversed pair is normalised.
    gutter_links: Dict[int, List[Link]] = {g: [] for g in range(max(0, ncols - 1))}
    col_of = {n.id: n.col for n in diagram.nodes}
    for link in diagram.links:
        good = min(col_of[link.src], col_of[link.dst])
        gutter_links[good].append(link)

    gutter_widths: Dict[int, float] = {}
    for g, links in gutter_links.items():
        widest = max([card_size(l)[0] for l in links], default=0.0)
        gutter_widths[g] = max(widest + GUTTER_PAD * 2, MIN_GUTTER)

    col_x: Dict[int, float] = {}
    cursor = M
    for col in columns:
        col_x[col] = cursor
        cursor += NODE_W
        if col in gutter_widths:
            cursor += gutter_widths[col]
    width = round(cursor + M, 2) if ncols > 1 else round(M * 2 + NODE_W, 2)

    max_col_h = max(col_heights.values())
    footer_pad = 26.0 if diagram.footer else 0.0
    band_pad = BAND_PAD if diagram.band else 0.0
    top = M + band_pad
    height = top + max_col_h + M + footer_pad

    boxes: Dict[str, NodeBox] = {}
    chips: List[ChipBox] = []
    for _ in range(4):
        boxes = {}
        for col, nodes in by_col.items():
            y = top + (height - footer_pad - top - M - max_col_h) / 2.0 + (max_col_h - col_heights[col]) / 2.0
            for node in nodes:
                h = node_height(node)
                boxes[node.id] = NodeBox(node, col_x[col], y, NODE_W, h)
                y += h + NODE_GAP

        chips = []
        for g, links in gutter_links.items():
            if not links:
                continue
            gx = col_x[g] + NODE_W
            gw = gutter_widths[g]
            links = sorted(
                links,
                key=lambda l: (boxes[l.src].cy + boxes[l.dst].cy) / 2.0,
            )
            desired: List[float] = []
            sizes: List[Tuple[float, float]] = []
            for link in links:
                sizes.append(card_size(link))
                src = boxes[link.src]
                dst = boxes[link.dst]
                desired.append((src.cy + dst.cy) / 2.0)
            centers = _spread(
                desired,
                [s[1] for s in sizes],
                top,
                height - footer_pad - M,
            )
            for link, center_y, (cw, ch) in zip(links, centers, sizes):
                x = gx + (gw - cw) / 2.0
                chips.append(
                    ChipBox(
                        link=link,
                        gutter=g,
                        x=x,
                        y=center_y - ch / 2.0,
                        w=cw,
                        h=ch,
                        src=boxes[link.src],
                        dst=boxes[link.dst],
                    )
                )
        bottom = max([c.y + c.h for c in chips], default=M + max_col_h)
        need = bottom + M + footer_pad
        if need > height + 0.5:
            height = round(need, 2)
            continue
        break

    gutters: List[GutterBox] = []
    for g, gw in gutter_widths.items():
        gutters.append(
            GutterBox(
                x=col_x[g] + NODE_W + 4,
                y=M - 10,
                w=gw - 8,
                h=height - footer_pad - M * 2 + 16,
            )
        )
    return FlowLayout(
        width=width,
        height=round(height, 2),
        nodes=list(boxes.values()),
        chips=chips,
        gutters=gutters,
    )
