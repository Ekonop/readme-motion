"""Command line interface for readme-motion."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from typing import List, Optional

from . import __version__
from .checks import check_file
from .icons import ICON_NAMES
from .model import SpecError
from .render import alt_text, snippet_html, theme_names, worst_case_width, write_svgs
from .spec import load

SKILL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SKILL_FILE = "SKILL.md"

EXAMPLE_FLOW = """diagram flow
name arch
title Edge Gateway Architecture
desc Animated flow diagram: browser clients reach the gateway over one animated link and services over another.

band Private network · zero relay
accent #38bdf8
speed 1.0

node browser "Any Browser" col=0 icon=browser tag="no install"
  item "HTTPS · WebSocket"
  item "Runs the web app"

node gateway "Edge Gateway" col=1 icon=shield tag="single node"
  item "TLS termination"
  item "Auth · rate limits"

node app "App Service" col=2 icon=server tag="replicated"
  item "REST + gRPC"
  item "Stateless"

link browser gateway "Public HTTPS" sub=":443 · WebSocket" style=bi tone=signal
link gateway app "Private mTLS" sub="service mesh" style=fwd tone=media
"""

EXAMPLE_CHART = """diagram chart
name latency
title Cold start latency (ms)
desc Animated bar chart comparing cold start latency across runtimes.

unit ms
accent #38bdf8

row "Rust host" 11 display="11 ms" note="native, no runtime"
row "Go host" 24 display="24 ms" note="single static binary"
row "Node / Electron" 168 display="168 ms" note="bundled runtime"
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="readme-motion",
        description="Generate animated, theme-aware SVG diagrams for READMEs.",
    )
    parser.add_argument("--version", action="version", version="readme-motion %s" % __version__)
    sub = parser.add_subparsers(dest="command")

    render_cmd = sub.add_parser("render", help="render a .motion or .json spec to SVG")
    render_cmd.add_argument("spec", help="path to a .motion (DSL) or .json spec")
    render_cmd.add_argument("-o", "--out", default="docs/assets", help="output directory (default: docs/assets)")
    render_cmd.add_argument("--theme", default="both", choices=["both", "dark", "light"])
    render_cmd.add_argument("--root", default=".", help="README root for snippet paths (default: .)")
    render_cmd.add_argument("--alt", default=None, help="override alt/description text")
    render_cmd.add_argument(
        "--img-width", type=int, default=None, help="width attribute in the embed snippet (default: natural width)"
    )
    render_cmd.add_argument("--snippet", action="store_true", help="print the README embed block")
    render_cmd.add_argument("--json", action="store_true", help="machine readable output")

    check_cmd = sub.add_parser("check", help="validate SVGs for GitHub, accessibility and motion safety")
    check_cmd.add_argument("paths", nargs="+")
    check_cmd.add_argument("--json", action="store_true")

    snippet_cmd = sub.add_parser("snippet", help="print the README embed block for already-rendered files")
    snippet_cmd.add_argument("stem", help="diagram name (files are <stem>-dark.svg and <stem>-light.svg)")
    snippet_cmd.add_argument("-o", "--out", default="docs/assets")
    snippet_cmd.add_argument("--root", default=".")
    snippet_cmd.add_argument("--width", type=int, default=900)
    snippet_cmd.add_argument("--alt", default="")
    snippet_cmd.add_argument("--theme", default="both", choices=["both", "dark", "light"])

    init_cmd = sub.add_parser("init", help="scaffold example specs and a README embed")
    init_cmd.add_argument("dir", nargs="?", default=".", help="project directory (default: .)")
    init_cmd.add_argument("--skill", action="store_true", help="also install the readme-motion agent skill")
    init_cmd.add_argument("--skill-dir", default=None, help="skill install root (default: <dir>/.agents/skills)")

    sub.add_parser("icons", help="list built-in icon names")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2
    try:
        if args.command == "render":
            return cmd_render(args)
        if args.command == "check":
            return cmd_check(args)
        if args.command == "snippet":
            return cmd_snippet(args)
        if args.command == "init":
            return cmd_init(args)
        if args.command == "icons":
            print("  ".join(ICON_NAMES))
            return 0
    except SpecError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    diagram = load(args.spec)
    written = write_svgs(diagram, args.out, args.theme)
    width = args.img_width or worst_case_width(diagram)
    snippet = snippet_html(
        diagram.name, args.out, width, alt_text(diagram, args.alt), theme_names(args.theme), args.root
    )
    if args.json:
        print(
            json.dumps(
                {
                    "diagram": diagram.name,
                    "kind": diagram.kind,
                    "width": width,
                    "files": [{"theme": t, "path": p} for t, p in written],
                    "snippet": snippet,
                },
                indent=2,
            )
        )
        return 0
    for theme_name, path in written:
        size_kb = os.path.getsize(path) / 1024.0
        print("  %s  (%.1f KB)" % (path, size_kb))
    if args.snippet:
        print()
        print(snippet)
    else:
        print("\nEmbed it with:\n")
        print(snippet)
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    paths: List[str] = []
    for raw in args.paths:
        if os.path.isdir(raw):
            for name in sorted(os.listdir(raw)):
                if name.endswith(".svg"):
                    paths.append(os.path.join(raw, name))
        else:
            paths.append(raw)
    results = [check_file(p) for p in paths]
    if args.json:
        print(
            json.dumps(
                [
                    {"path": r.path, "ok": r.ok, "errors": r.errors, "warnings": r.warnings}
                    for r in results
                ],
                indent=2,
            )
        )
    else:
        for result in results:
            status = "ok" if result.ok else "FAIL"
            print("%-4s %s" % (status, result.path))
            for error in result.errors:
                print("     error: %s" % error)
            for warning in result.warnings:
                print("     warn:  %s" % warning)
        bad = [r for r in results if not r.ok]
        print("\n%d file(s), %d error(s)" % (len(results), sum(len(r.errors) for r in results)))
        del bad
    return 0 if all(r.ok for r in results) else 1


def cmd_snippet(args: argparse.Namespace) -> int:
    print(snippet_html(args.stem, args.out, args.width, args.alt, theme_names(args.theme), args.root))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    base = os.path.abspath(args.dir)
    os.makedirs(os.path.join(base, "diagrams"), exist_ok=True)
    os.makedirs(os.path.join(base, "docs", "assets"), exist_ok=True)
    flow_path = os.path.join(base, "diagrams", "arch.motion")
    chart_path = os.path.join(base, "diagrams", "latency.motion")
    if not os.path.exists(flow_path):
        with open(flow_path, "w", encoding="utf-8") as handle:
            handle.write(EXAMPLE_FLOW)
    if not os.path.exists(chart_path):
        with open(chart_path, "w", encoding="utf-8") as handle:
            handle.write(EXAMPLE_CHART)
    print("created  diagrams/arch.motion")
    print("created  diagrams/latency.motion")
    if args.skill:
        root = args.skill_dir or os.path.join(base, ".agents", "skills")
        target_dir = os.path.join(root, "readme-motion")
        os.makedirs(target_dir, exist_ok=True)
        target = os.path.join(target_dir, SKILL_FILE)
        shutil.copyfile(os.path.join(SKILL_DIR, SKILL_FILE), target)
        print("created  %s" % os.path.relpath(target, base))
    print("\nnext:")
    print("  readme-motion render diagrams/arch.motion --snippet")
    print("  readme-motion render diagrams/latency.motion --snippet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
