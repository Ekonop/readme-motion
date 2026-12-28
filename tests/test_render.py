import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

from readme_motion.checks import check_file, check_text
from readme_motion.layout import layout_flow
from readme_motion.model import Link
from readme_motion.render import render, snippet_html, write_svgs
from readme_motion.spec import parse_dsl
from readme_motion.theme import DARK, LIGHT

FLOW = """
diagram flow
name arch
title Edge <Gateway> & Friends
desc Browser to gateway over an animated link.
band Private network
node browser "Any Browser" col=0 icon=browser tag="no install"
  item "HTTPS"
  item "Web app"
node gateway "Gateway" col=1 icon=shield
  item "TLS"
link browser gateway "Public HTTPS" sub=":443" style=bi tone=signal
link browser gateway "Pinned" sub="health probe" style=fwd tone=media
"""

TWO_COL = """
diagram flow
name two
title Two columns
desc Simple
node a "A" col=0
node b "B" col=1
link a b "only"
"""

CHART = """
diagram chart
name latency
title Latency
desc Bars
unit ms
row "Rust" 11 display="11 ms" note="native"
row "Node" 168
"""


class TestRender(unittest.TestCase):
    def test_flow_parses_as_xml(self):
        d = parse_dsl(FLOW)
        svg = render(d, DARK)
        root = ET.fromstring(svg)
        self.assertEqual(root.tag.split("}")[-1], "svg")
        self.assertEqual(root.attrib["role"], "img")

    def test_contains_animation_and_reduced_motion(self):
        svg = render(parse_dsl(FLOW), DARK)
        self.assertIn("@keyframes rmDash", svg)
        self.assertIn("prefers-reduced-motion", svg)
        self.assertNotIn("<script", svg)

    def test_escapes_text(self):
        svg = render(parse_dsl(FLOW), DARK)
        self.assertIn("Edge &lt;Gateway&gt; &amp; Friends", svg)

    def test_themes_differ(self):
        d = parse_dsl(FLOW)
        dark = render(d, DARK)
        light = render(d, LIGHT)
        self.assertIn("#0b0d13", dark)
        self.assertIn("#ffffff", light)
        self.assertNotEqual(dark, light)

    def test_two_links_do_not_overlap(self):
        d = parse_dsl(FLOW)
        layout = layout_flow(d)
        self.assertEqual(len(layout.chips), 2)
        first, second = sorted(layout.chips, key=lambda c: c.y)
        self.assertGreaterEqual(second.y - (first.y + first.h), 13.0)
        # stays inside the canvas
        for chip in layout.chips:
            self.assertGreaterEqual(chip.y, 0)
            self.assertLessEqual(chip.y + chip.h, layout.height)

    def test_chart_bars_and_delays(self):
        svg = render(parse_dsl(CHART), DARK)
        self.assertIn("@keyframes rmGrow", svg)
        self.assertIn("animation-delay:0.06s", svg)
        self.assertIn("11 ms", svg)

    def test_chart_gradient_not_flat(self):
        svg = render(parse_dsl(CHART), DARK)
        stops = set(re.findall(r'stop-color="(#[0-9a-fA-F]{6})"', svg))
        self.assertGreaterEqual(len(stops), 3)

    def test_write_pair_and_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = write_svgs(parse_dsl(FLOW), tmp, "both")
            self.assertEqual([t for t, _ in written], ["dark", "light"])
            for _theme, path in written:
                result = check_file(path)
                self.assertTrue(result.ok, "%s: %s" % (path, result.errors))
                self.assertFalse(result.warnings, "%s: %s" % (path, result.warnings))

    def test_snippet_paths(self):
        html = snippet_html("arch", "docs/assets", 900, "A & B", ["dark", "light"], root=".")
        self.assertIn('srcset="docs/assets/arch-dark.svg"', html)
        self.assertIn('srcset="docs/assets/arch-light.svg"', html)
        self.assertIn('alt="A &amp; B"', html)
        self.assertIn("prefers-color-scheme: dark", html)

    def test_single_theme_snippet(self):
        html = snippet_html("arch", "docs/assets", 900, "x", ["dark"])
        self.assertTrue(html.startswith('<img'))
        self.assertNotIn("<picture>", html)


class TestChecks(unittest.TestCase):
    def test_flags_script(self):
        result = check_text('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
        self.assertFalse(result.ok)
        self.assertTrue(any("script" in e for e in result.errors))

    def test_flags_missing_reduced_motion(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg"><style>@keyframes a{from{opacity:0}}</style>'
            '<rect class="a" width="1" height="1"/></svg>'
        )
        result = check_text(svg)
        self.assertFalse(result.ok)
        self.assertTrue(any("prefers-reduced-motion" in e for e in result.errors))

    def test_flags_external_url(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.test/x.png"/></svg>'
        result = check_text(svg)
        self.assertFalse(result.ok)

    def test_warns_layout_property(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg"><style>@keyframes a{from{width:0px}}'
            "@media (prefers-reduced-motion: reduce){*{animation:none}}</style>"
            '<rect width="1" height="1"/></svg>'
        )
        result = check_text(svg)
        self.assertTrue(any("width" in w for w in result.warnings))

    def test_missing_file(self):
        result = check_file("/definitely/not/here.svg")
        self.assertFalse(result.ok)


if __name__ == "__main__":
    unittest.main()
