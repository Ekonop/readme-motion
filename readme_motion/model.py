"""Data model for readme-motion diagrams."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Union


class SpecError(Exception):
    """Raised when a diagram spec is malformed."""


@dataclass
class Node:
    id: str
    title: str
    col: int = 0
    tag: str = ""
    icon: str = "box"
    items: List[str] = field(default_factory=list)


@dataclass
class Link:
    src: str
    dst: str
    label: str
    sub: str = ""
    style: str = "bi"  # bi | fwd | rev
    tone: str = "media"  # media | signal | accent | muted
    packets: bool = True


@dataclass
class FlowDiagram:
    name: str
    title: str
    desc: str = ""
    accent: Optional[str] = None
    speed: float = 1.0
    nodes: List[Node] = field(default_factory=list)
    links: List[Link] = field(default_factory=list)
    footer: str = ""
    band: str = ""
    kind: str = "flow"


@dataclass
class ChartRow:
    label: str
    value: float
    display: str = ""
    note: str = ""
    tone: str = "accent"


@dataclass
class ChartDiagram:
    name: str
    title: str
    desc: str = ""
    accent: Optional[str] = None
    speed: float = 1.0
    unit: str = ""
    max_value: Optional[float] = None
    lower_better: Optional[bool] = None  # None: no best-row marker; True: lowest wins; False: highest wins
    rows: List[ChartRow] = field(default_factory=list)
    footer: str = ""
    kind: str = "chart"


Diagram = Union[FlowDiagram, ChartDiagram]
