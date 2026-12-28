import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

from readme_motion.checks import check_file, check_text
from readme_motion.layout import fit_text, layout_flow, text_width
from readme_motion.model import Link
from readme_motion.render import render, snippet_html, write_svgs
from readme_motion.render_chart import render_chart
from readme_motion.render_flow import fmt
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

    def test_flow_long_labels_are_truncated(self):
        long_label = "A very long link label that keeps going well past any reasonable chip"
        long_title = "A very long node title that would overflow the node card on its own"
        d = parse_dsl(
            'diagram flow\nname wide\ntitle Wide\ndesc d\n'
            'node a "%s" col=0 icon=server\n  item "An item caption far too long for its pill container"\n'
            'node b "B" col=1\nlink a b "%s" sub="a very long monospace sub label too"\n'
            % (long_title, long_label)
        )
        svg = render(d, DARK)
        self.assertIn("\u2026", svg)
        self.assertNotIn(long_label, svg)
        result = check_text(svg)
        self.assertFalse(any("overflow" in w for w in result.warnings), result.warnings)

    def test_chart_long_labels_fit_and_widen(self):
        label = "A bar label much longer than the old 210 px left gutter could ever hold"
        note = "an also very long note underneath the row label"
        d = parse_dsl(
            'diagram chart\nname c\ntitle T\ndesc d\n'
            'row "%s" 5 display="5" note="%s"\nrow "B" 2\n' % (label, note)
        )
        svg = render_chart(d, DARK)
        width = float(re.search(r'viewBox="0 0 ([0-9.]+)', svg).group(1))
        self.assertGreater(width, 820.0)
        self.assertIn("\u2026", svg)
        self.assertNotIn(">" + label + "<", svg)
        result = check_text(svg)
        self.assertFalse(any("overflow" in w for w in result.warnings), result.warnings)

    def test_chart_labels_within_gutter(self):
        d = parse_dsl(
            'diagram chart\nname c\ntitle T\ndesc d\nrow "Moderate label" 5\nrow "Other" 2\n'
        )
        svg = render_chart(d, DARK)
        label = re.search(r'<text x="24" y="[0-9.]+" class="sans" font-size="12.5"[^>]*>([^<]+)</text>', svg)
        self.assertIsNotNone(label)
        self.assertLessEqual(text_width(label.group(1), 12.5), 210.0 - 24.0 - 12.0)

    def test_fit_text(self):
        self.assertEqual(fit_text("short", 200, 12), "short")
        out = fit_text("x" * 100, 100, 12)
        self.assertTrue(out.endswith("\u2026"))
        self.assertLessEqual(text_width(out, 12), 100)
        self.assertEqual(fit_text("anything", 0, 12), "anything")

    def test_lower_better_marks_best_row(self):
        spec = 'diagram chart\nname c\ntitle T\ndesc d\n%srow "Fast" 11 display="11"\nrow "Slow" 168 display="168"\n'
        self.assertNotIn(">best<", render_chart(parse_dsl(spec % ""), DARK))
        low = render_chart(parse_dsl(spec % "lower_better true\n"), DARK)
        high = render_chart(parse_dsl(spec % "lower_better false\n"), DARK)

        def best_y(svg):
            root = ET.fromstring(svg)
            for node in root.iter("{http://www.w3.org/2000/svg}text"):
                if (node.text or "").strip() == "best":
                    return float(node.attrib["y"])
            return None

        def value_y(svg, text):
            root = ET.fromstring(svg)
            for node in root.iter("{http://www.w3.org/2000/svg}text"):
                if (node.text or "").strip() == text:
                    return float(node.attrib["y"])
            return None

        self.assertAlmostEqual(best_y(low), value_y(low, "11"), delta=1.5)
        self.assertAlmostEqual(best_y(high), value_y(high, "168"), delta=1.5)

    def test_speed_scales_chart_animation(self):
        spec = (
            'diagram chart\nname c\ntitle T\ndesc d\nspeed 2.0\n'
            'row "a" 1\nrow "b" 2\n'
        )
        svg = render_chart(parse_dsl(spec), DARK)
        self.assertIn("animation:rmGrow %ss" % fmt(0.95 / 2.0), svg)
        self.assertIn("animation-delay:%ss" % fmt(0.06 / 2.0), svg)

    def test_speed_scales_flow_packets(self):
        spec = FLOW + "speed 2.0\n"
        d = parse_dsl(spec)
        svg = render(d, DARK)
        self.assertIn("animation:rmPk1 %ss ease-in-out %ss infinite" % (fmt(2.2 / 2.0), fmt(0.0)), svg)
        self.assertIn("animation:rmPk2 %ss ease-in-out %ss infinite" % (fmt(2.2 / 2.0), fmt(1.1 / 2.0)), svg)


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

    def test_warns_text_overflowing_canvas(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 80">'
            '<text x="10" y="30" font-size="12">%s</text></svg>' % ("word " * 20).strip()
        )
        result = check_text(svg)
        self.assertTrue(any("overflow" in w for w in result.warnings), result.warnings)

    def test_text_inside_canvas_not_flagged(self):
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 80" role="img" aria-label="x">'
            '<title>x</title><desc>x</desc>'
            '<text x="100" y="30" text-anchor="middle" font-size="12">short</text></svg>'
        )
        result = check_text(svg)
        self.assertFalse(any("overflow" in w for w in result.warnings), result.warnings)


if __name__ == "__main__":
    unittest.main()
