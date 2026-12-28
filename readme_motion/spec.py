"""Spec parsing: a tiny line-based DSL plus JSON."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from .model import (
    ChartDiagram,
    ChartRow,
    Diagram,
    FlowDiagram,
    Link,
    Node,
    SpecError,
)

_KV = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)=(?:"((?:[^"\\]|\\.)*)"|(\S+))')
_HEX_COLOR = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")


def _is_hex_color(token: str) -> bool:
    return bool(_HEX_COLOR.fullmatch(token))


def strip_inline_comment(line: str, allow_hex_color: bool = False) -> str:
    """Remove a trailing `# comment` that is outside quoted strings.

    `#` starts a comment only at the start of a token (line start or after
    whitespace), so values such as `C#` survive. On the `accent` directive the
    leading `#rrggbb` argument is kept when ``allow_hex_color`` is set.
    """
    out: List[str] = []
    hex_kept = False
    in_quote = False
    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(line[i + 1])
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (i == 0 or line[i - 1] in " \t"):
            end = i
            while end < n and line[end] not in " \t":
                end += 1
            token = line[i:end]
            if allow_hex_color and not hex_kept and _is_hex_color(token):
                hex_kept = True
                out.append(token)
                i = end
                continue
            break
        out.append(ch)
        i += 1
    return "".join(out).rstrip()


def _optional_bool(value: Any) -> Optional[bool]:
    if value is None:
        return None
    if isinstance(value, str):
        return _truthy(value)
    return bool(value)


def _split_line(line: str) -> Tuple[List[str], Dict[str, str]]:
    """Split one DSL line into positional tokens and key=value pairs."""
    kv: Dict[str, str] = {}
    for m in _KV.finditer(line):
        raw = m.group(2)
        if raw is not None:
            raw = re.sub(r"\\(.)", r"\1", raw)
        else:
            raw = m.group(3)
        kv[m.group(1)] = raw
    rest = _KV.sub(" ", line)
    positionals: List[str] = []
    i, n = 0, len(rest)
    while i < n:
        ch = rest[i]
        if ch in " \t":
            i += 1
            continue
        if ch == '"':
            j = i + 1
            buf: List[str] = []
            while j < n and rest[j] != '"':
                if rest[j] == "\\" and j + 1 < n:
                    buf.append(rest[j + 1])
                    j += 2
                else:
                    buf.append(rest[j])
                    j += 1
            positionals.append("".join(buf))
            i = j + 1
        else:
            j = i
            while j < n and rest[j] not in " \t":
                j += 1
            positionals.append(rest[i:j])
            i = j
    return positionals, kv


def _truthy(value: str) -> bool:
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def parse_dsl(text: str, default_name: str = "diagram") -> Diagram:
    kind = ""
    name = default_name
    title = ""
    desc = ""
    footer = ""
    band = ""
    accent = None
    speed = 1.0
    unit = ""
    max_value = None
    lower_better: Optional[bool] = None

    nodes: Dict[str, Node] = {}
    order: List[str] = []
    links: List[Link] = []
    rows: List[ChartRow] = []
    current_node: Node = None  # type: ignore[assignment]

    for lineno, raw_line in enumerate(text.splitlines(), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        directive = stripped.split(None, 1)[0]
        line = strip_inline_comment(stripped, allow_hex_color=(directive == "accent")).strip()
        if not line:
            continue
        pos, kv = _split_line(line)
        if not pos:
            continue
        key = pos[0]

        def need(index: int, what: str) -> str:
            if len(pos) <= index:
                raise SpecError("line %d: %s needs a %s" % (lineno, key, what))
            return pos[index]

        try:
            if key == "diagram":
                kind = need(1, "kind (flow or chart)").lower()
            elif key == "name":
                name = need(1, "name")
            elif key == "title":
                title = positionals_text(pos)
            elif key == "desc":
                desc = positionals_text(pos)
            elif key == "footer":
                footer = positionals_text(pos)
            elif key == "band":
                band = positionals_text(pos)
            elif key == "accent":
                accent = need(1, "hex color")
            elif key == "speed":
                speed = float(need(1, "number"))
            elif key == "unit":
                unit = need(1, "unit")
            elif key == "max":
                max_value = float(need(1, "number"))
            elif key == "lower_better":
                lower_better = _truthy(need(1, "true/false"))
            elif key == "node":
                nid = need(1, "node id")
                if nid in nodes:
                    raise SpecError("line %d: duplicate node id %r" % (lineno, nid))
                node = Node(
                    id=nid,
                    title=positionals_text(pos, 2),
                    col=int(kv.get("col", 0)),
                    tag=kv.get("tag", ""),
                    icon=kv.get("icon", "box"),
                )
                nodes[nid] = node
                order.append(nid)
                current_node = node
            elif key == "item":
                if current_node is None:
                    raise SpecError("line %d: item must follow a node" % lineno)
                current_node.items.append(positionals_text(pos, 1))
            elif key == "link":
                src = need(1, "source node id")
                dst = need(2, "target node id")
                links.append(
                    Link(
                        src=src,
                        dst=dst,
                        label=positionals_text(pos, 3),
                        sub=kv.get("sub", ""),
                        style=kv.get("style", "bi").lower(),
                        tone=kv.get("tone", "media").lower(),
                        packets=_truthy(kv.get("packets", "1")),
                    )
                )
                current_node = None
            elif key == "row":
                label = need(1, "row label")
                value = float(need(2, "numeric value"))
                rows.append(
                    ChartRow(
                        label=label,
                        value=value,
                        display=kv.get("display", ""),
                        note=kv.get("note", ""),
                        tone=kv.get("tone", "accent").lower(),
                    )
                )
            else:
                raise SpecError("line %d: unknown directive %r" % (lineno, key))
        except ValueError as exc:
            raise SpecError("line %d: %s" % (lineno, exc)) from exc

    if not kind:
        raise SpecError("missing `diagram flow` or `diagram chart` header")
    if kind == "flow":
        diagram: Diagram = FlowDiagram(
            name=name,
            title=title or name,
            desc=desc,
            accent=accent,
            speed=speed,
            nodes=[nodes[i] for i in order],
            links=links,
            footer=footer,
            band=band,
        )
    elif kind == "chart":
        diagram = ChartDiagram(
            name=name,
            title=title or name,
            desc=desc,
            accent=accent,
            speed=speed,
            unit=unit,
            max_value=max_value,
            lower_better=lower_better,
            rows=rows,
            footer=footer,
        )
    else:
        raise SpecError("unknown diagram kind %r (use flow or chart)" % kind)
    validate(diagram)
    return diagram


def positionals_text(pos: List[str], start: int = 1) -> str:
    return " ".join(pos[start:]).strip()


def parse_json(data: Dict[str, Any], default_name: str = "diagram") -> Diagram:
    kind = str(data.get("kind", data.get("diagram", "flow"))).lower()
    base = dict(
        name=str(data.get("name", default_name)),
        title=str(data.get("title", data.get("name", default_name))),
        desc=str(data.get("desc", "")),
        accent=data.get("accent"),
        speed=float(data.get("speed", 1.0)),
        footer=str(data.get("footer", "")),
    )
    if kind == "flow":
        nodes = [
            Node(
                id=str(n["id"]),
                title=str(n.get("title", n["id"])),
                col=int(n.get("col", 0)),
                tag=str(n.get("tag", "")),
                icon=str(n.get("icon", "box")),
                items=[str(i) for i in n.get("items", [])],
            )
            for n in data.get("nodes", [])
        ]
        links = [
            Link(
                src=str(l["src"]),
                dst=str(l["dst"]),
                label=str(l.get("label", "")),
                sub=str(l.get("sub", "")),
                style=str(l.get("style", "bi")).lower(),
                tone=str(l.get("tone", "media")).lower(),
                packets=bool(l.get("packets", True)),
            )
            for l in data.get("links", [])
        ]
        diagram: Diagram = FlowDiagram(
            nodes=nodes, links=links, band=str(data.get("band", "")), **base
        )
    elif kind == "chart":
        rows = [
            ChartRow(
                label=str(r["label"]),
                value=float(r["value"]),
                display=str(r.get("display", "")),
                note=str(r.get("note", "")),
                tone=str(r.get("tone", "accent")).lower(),
            )
            for r in data.get("rows", [])
        ]
        diagram = ChartDiagram(
            rows=rows,
            unit=str(data.get("unit", "")),
            max_value=data.get("max"),
            lower_better=_optional_bool(data.get("lower_better")),
            **base,
        )
    else:
        raise SpecError("unknown diagram kind %r (use flow or chart)" % kind)
    validate(diagram)
    return diagram


def load(path: str) -> Diagram:
    if not os.path.exists(path):
        raise SpecError("spec not found: %s" % path)
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    default_name = os.path.splitext(os.path.basename(path))[0]
    if path.lower().endswith(".json"):
        try:
            return parse_json(json.loads(text), default_name)
        except json.JSONDecodeError as exc:
            raise SpecError("invalid JSON: %s" % exc) from exc
    return parse_dsl(text, default_name)


def validate(diagram: Diagram) -> None:
    if diagram.kind == "flow":
        assert isinstance(diagram, FlowDiagram)
        if not diagram.nodes:
            raise SpecError("flow diagram needs at least one node")
        if diagram.speed <= 0:
            raise SpecError("speed must be greater than 0")
        cols = sorted({n.col for n in diagram.nodes})
        if cols != list(range(len(cols))):
            raise SpecError("node columns must be contiguous from 0; got %s" % cols)
        index = {n.id: n for n in diagram.nodes}
        for link in diagram.links:
            for endpoint, label in ((link.src, "src"), (link.dst, "dst")):
                if endpoint not in index:
                    raise SpecError("link %s refers to unknown node %r" % (label, endpoint))
            if link.src == link.dst:
                raise SpecError("link %r connects a node to itself" % link.label)
            span = abs(index[link.dst].col - index[link.src].col)
            if span != 1:
                raise SpecError(
                    "link %r joins columns %d and %d; links must join adjacent columns"
                    % (link.label, index[link.src].col, index[link.dst].col)
                )
            if link.style not in ("bi", "fwd", "rev"):
                raise SpecError("unknown link style %r (bi, fwd, rev)" % link.style)
        for node in diagram.nodes:
            if node.col < 0:
                raise SpecError("node %r has negative column" % node.id)
    else:
        assert isinstance(diagram, ChartDiagram)
        if not diagram.rows:
            raise SpecError("chart diagram needs at least one row")
        if diagram.speed <= 0:
            raise SpecError("speed must be greater than 0")
        for row in diagram.rows:
            if row.value < 0:
                raise SpecError("chart row %r has a negative value" % row.label)
