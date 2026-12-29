"""readme-motion MCP server — animated README diagrams as MCP tools.

Run over stdio:

    python server.py            # from the repo root, or
    readme-motion-mcp           # console script (pip install 'readme-motion[mcp]')

Tools:
    render_diagram     spec text -> dark/light animated SVGs + README embed snippet
    check_svg          validate SVG files (or raw SVG text) for GitHub/motion safety
    get_spec_reference the .motion spec reference and worked examples
    list_icons         built-in icon names usable in flow specs
"""

from __future__ import annotations

import os
from typing import Annotated, Any, Dict, List, Optional

from pydantic import Field
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .checks import check_file, check_text
from .cli import EXAMPLE_CHART, EXAMPLE_FLOW, SKILL_DIR, SKILL_FILE
from .icons import ICON_NAMES
from .model import SpecError
from .render import alt_text, render, snippet_html, theme_names, worst_case_width, write_svgs
from .spec import parse_dsl, parse_json
from .theme import THEMES

server = MCPServer(
    name="readme-motion",
    instructions=(
        "Generate animated, theme-aware SVG diagrams for READMEs from a tiny .motion spec. "
        "Workflow: get_spec_reference for the spec format and examples, render_diagram to "
        "write dark/light SVGs and get the README embed snippet, check_svg to validate. "
        "Everything is local and deterministic; CSS-only motion, no JavaScript."
    ),
)


def _parse(spec: str):
    text = spec.strip()
    if text.startswith("{"):
        import json

        return parse_json(json.loads(text))
    return parse_dsl(spec)


def render_diagram_impl(
    spec: str,
    out_dir: str = "docs/assets",
    theme: str = "both",
    root: str = ".",
    write_files: bool = True,
) -> Dict[str, Any]:
    diagram = _parse(spec)
    names = theme_names(theme)
    files: List[Dict[str, Any]] = []
    if write_files:
        for theme_name, path in write_svgs(diagram, out_dir, theme):
            result = check_file(path)
            files.append(
                {
                    "theme": theme_name,
                    "path": path,
                    "size_kb": round(os.path.getsize(path) / 1024.0, 1),
                    "check_ok": result.ok,
                    "errors": result.errors,
                    "warnings": result.warnings,
                }
            )
    else:
        for theme_name in names:
            svg = render(diagram, THEMES[theme_name])
            result = check_text(svg, path="%s-%s.svg" % (diagram.name, theme_name))
            files.append(
                {
                    "theme": theme_name,
                    "path": os.path.join(out_dir, "%s-%s.svg" % (diagram.name, theme_name)),
                    "size_kb": round(len(svg.encode("utf-8")) / 1024.0, 1),
                    "check_ok": result.ok,
                    "errors": result.errors,
                    "warnings": result.warnings,
                }
            )
    width = worst_case_width(diagram)
    snippet = snippet_html(diagram.name, out_dir, width, alt_text(diagram), names, root)
    return {
        "diagram": diagram.name,
        "kind": diagram.kind,
        "width": width,
        "files": files,
        "snippet": snippet,
        "written": write_files,
    }


@server.tool()
def render_diagram(
    spec: Annotated[
        str,
        Field(
            description="The .motion spec text (flow or chart DSL), or a JSON spec object as text. "
            "Call get_spec_reference first if you do not know the format.",
            min_length=10,
        ),
    ],
    out_dir: Annotated[
        str, Field(description="Output directory for the SVGs, relative to the repo root.")
    ] = "docs/assets",
    theme: Annotated[str, Field(description="'both' (dark+light), 'dark', or 'light'.")] = "both",
    root: Annotated[str, Field(description="README root used for snippet paths.")] = ".",
    write_files: Annotated[
        bool, Field(description="Write the SVG files to disk. False = dry run with sizes/checks only.")
    ] = True,
) -> Dict[str, Any]:
    """Render a .motion spec to animated dark/light SVGs plus the README embed snippet.

    Writes <name>-dark.svg and <name>-light.svg into out_dir, validates each with
    the built-in checker, and returns file paths, sizes, check results, and the
    <picture> embed block to paste into the README.
    """
    try:
        return render_diagram_impl(spec, out_dir, theme, root, write_files)
    except SpecError as exc:
        raise ToolError("invalid spec: %s" % exc) from exc


@server.tool()
def check_svg(
    paths: Annotated[
        Optional[List[str]],
        Field(description="SVG file paths (or directories of SVGs) to validate."),
    ] = None,
    svg_text: Annotated[
        Optional[str], Field(description="Raw SVG markup to validate instead of files.")
    ] = None,
) -> Dict[str, Any]:
    """Validate SVGs for GitHub rendering, accessibility, and motion safety."""
    results = []
    if svg_text:
        r = check_text(svg_text)
        results.append({"path": r.path, "ok": r.ok, "errors": r.errors, "warnings": r.warnings})
    for raw in paths or []:
        if os.path.isdir(raw):
            targets = [
                os.path.join(raw, n) for n in sorted(os.listdir(raw)) if n.endswith(".svg")
            ]
        else:
            targets = [raw]
        for target in targets:
            if not os.path.isfile(target):
                results.append(
                    {"path": target, "ok": False, "errors": ["file not found"], "warnings": []}
                )
                continue
            r = check_file(target)
            results.append(
                {"path": r.path, "ok": r.ok, "errors": r.errors, "warnings": r.warnings}
            )
    if not results:
        raise ToolError("pass paths and/or svg_text")
    return {
        "ok": all(r["ok"] for r in results),
        "files": results,
        "error_count": sum(len(r["errors"]) for r in results),
    }


@server.tool()
def get_spec_reference() -> Dict[str, Any]:
    """Return the .motion spec reference (the agent skill doc) and worked examples."""
    reference = ""
    skill_path = os.path.join(SKILL_DIR, SKILL_FILE)
    if os.path.isfile(skill_path):
        with open(skill_path, encoding="utf-8") as handle:
            reference = handle.read()
    return {
        "reference": reference,
        "example_flow": EXAMPLE_FLOW,
        "example_chart": EXAMPLE_CHART,
        "icons": list(ICON_NAMES),
    }


@server.tool()
def list_icons() -> Dict[str, Any]:
    """List the built-in icon names usable as icon=<name> in flow specs."""
    return {"icons": list(ICON_NAMES)}


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
