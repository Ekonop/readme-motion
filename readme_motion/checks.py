"""Static checks for generated SVGs: safe for GitHub, accessible, cheap to paint."""

from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import List

ALLOWED_ANIMATED = {"transform", "opacity", "stroke-dashoffset", "stroke-dasharray"}
MAX_BYTES = 220 * 1024


@dataclass
class Result:
    path: str
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


_KEYFRAMES = re.compile(r"@keyframes\s+[\w-]+\s*\{(.*?)\}\s*\}", re.S)
_ANIM_PROP = re.compile(r"([a-z-]+)\s*:")
_EXT_REF = re.compile(r"""(?:href|src)\s*=\s*["']https?://|url\(\s*["']?https?://""", re.I)


def check_file(path: str) -> Result:
    result = Result(path=path)
    if not os.path.exists(path):
        result.errors.append("file not found")
        return result
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        result.warnings.append("large file: %.1f KB (keep diagrams under 200 KB)" % (size / 1024.0))
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    return check_text(text, path, result)


def check_text(text: str, path: str = "<memory>", result: Result = None) -> Result:
    if result is None:
        result = Result(path=path)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        result.errors.append("not valid XML: %s" % exc)
        return result

    if not root.tag.endswith("svg"):
        result.errors.append("root element is not <svg>")
    if not _local(root.tag) == "svg":
        result.errors.append("unexpected root element")
    for node in root.iter():
        tag = _local(node.tag)
        if tag in ("script", "foreignObject"):
            result.errors.append("contains <%s>, which GitHub strips or blocks" % tag)
        for name, value in node.attrib.items():
            if name.lower().startswith("on"):
                result.errors.append("has inline event handler %s=..." % name)
            if name in ("href", "xlink:href") and re.match(r"^https?://", value, re.I):
                result.errors.append("references external resource %s" % value)
            if name == "style" and "url(http" in value.replace(" ", "").lower():
                result.errors.append("references external resource in style")
    if _EXT_REF.search(text):
        result.errors.append("references an external URL (embeds must be self-contained)")

    # accessibility metadata
    if root.attrib.get("role") != "img":
        result.warnings.append('missing role="img"')
    if not root.attrib.get("aria-label"):
        result.warnings.append("missing aria-label")
    if root.find("{http://www.w3.org/2000/svg}title") is None:
        result.warnings.append("missing <title>")
    if root.find("{http://www.w3.org/2000/svg}desc") is None:
        result.warnings.append("missing <desc>")

    # motion safety
    animated = "@keyframes" in text or "<animate" in text
    if animated and "prefers-reduced-motion" not in text:
        result.errors.append("animates but has no prefers-reduced-motion override")
    for block in _KEYFRAMES.findall(text):
        for prop in _ANIM_PROP.findall(block):
            if prop in ("animation", "animation-name", "animation-duration", "from", "to"):
                continue
            if prop not in ALLOWED_ANIMATED and not prop.startswith("animation"):
                result.warnings.append(
                    "animates %r; prefer transform/opacity/stroke-dashoffset" % prop
                )
    if "<animate" in text or "<animateTransform" in text:
        result.warnings.append("uses SMIL animation; CSS keyframes are more widely supported")

    # pair check
    base, _ext = os.path.splitext(path)
    if path.endswith(".svg"):
        if base.endswith("-dark"):
            if not os.path.exists(base[:-5] + "-light.svg"):
                result.warnings.append("no light variant next to this file")
        if base.endswith("-light"):
            if not os.path.exists(base[:-6] + "-dark.svg"):
                result.warnings.append("no dark variant next to this file")
    return result


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag
