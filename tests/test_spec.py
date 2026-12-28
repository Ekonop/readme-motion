import unittest

from readme_motion.model import ChartDiagram, FlowDiagram, Link, SpecError
from readme_motion.spec import parse_dsl, parse_json

FLOW = """
diagram flow
name arch
title Edge & Gateway
desc Animated diagram with <tags> and "quotes".
band Private network
accent #38bdf8
speed 1.5

node browser "Any Browser" col=0 icon=browser tag="no install"
  item "HTTPS"
  item "Web app"

node gateway "Gateway" col=1 icon=shield
  item "TLS"

link browser gateway "Public" sub=":443" style=bi tone=signal
"""

CHART = """
diagram chart
title Latency
unit ms
max 200
row "Rust" 11 display="11 ms" note="native"
row "Node" 168 tone=media
"""


class TestDsl(unittest.TestCase):
    def test_flow(self):
        d = parse_dsl(FLOW)
        self.assertIsInstance(d, FlowDiagram)
        self.assertEqual(d.name, "arch")
        self.assertEqual(d.title, "Edge & Gateway")
        self.assertEqual(d.accent, "#38bdf8")
        self.assertEqual(d.speed, 1.5)
        self.assertEqual(d.band, "Private network")
        self.assertEqual(len(d.nodes), 2)
        self.assertEqual(d.nodes[0].items, ["HTTPS", "Web app"])
        self.assertEqual(d.nodes[0].tag, "no install")
        self.assertEqual(d.nodes[1].icon, "shield")
        self.assertEqual(len(d.links), 1)
        link = d.links[0]
        self.assertEqual((link.src, link.dst, link.style, link.tone), ("browser", "gateway", "bi", "signal"))

    def test_chart(self):
        d = parse_dsl(CHART)
        self.assertIsInstance(d, ChartDiagram)
        self.assertEqual(d.unit, "ms")
        self.assertEqual(d.max_value, 200.0)
        self.assertEqual(d.rows[0].display, "11 ms")
        self.assertEqual(d.rows[1].tone, "media")

    def test_unknown_directive(self):
        with self.assertRaises(SpecError) as ctx:
            parse_dsl("diagram flow\nnode a \"A\"\nbanana x\n")
        self.assertIn("unknown directive", str(ctx.exception))

    def test_unknown_link_node(self):
        with self.assertRaises(SpecError):
            parse_dsl('diagram flow\nnode a "A"\nlink a ghost "x"\n')

    def test_non_adjacent_columns(self):
        with self.assertRaises(SpecError) as ctx:
            parse_dsl(
                'diagram flow\nnode a "A" col=0\nnode mid "M" col=1\n'
                'node b "B" col=2\nlink a b "x"\n'
            )
        self.assertIn("adjacent columns", str(ctx.exception))

    def test_columns_must_be_contiguous(self):
        with self.assertRaises(SpecError):
            parse_dsl('diagram flow\nnode a "A" col=0\nnode b "B" col=2\n')

    def test_missing_header(self):
        with self.assertRaises(SpecError):
            parse_dsl('node a "A"\n')

    def test_duplicate_node(self):
        with self.assertRaises(SpecError):
            parse_dsl('diagram flow\nnode a "A"\nnode a "B"\n')


class TestJson(unittest.TestCase):
    def test_flow_json(self):
        d = parse_json(
            {
                "kind": "flow",
                "name": "j",
                "title": "J",
                "nodes": [
                    {"id": "a", "title": "A", "col": 0, "items": ["x"]},
                    {"id": "b", "title": "B", "col": 1},
                ],
                "links": [{"src": "a", "dst": "b", "label": "go"}],
            }
        )
        self.assertIsInstance(d, FlowDiagram)
        self.assertEqual(d.links[0].style, "bi")
        self.assertTrue(d.links[0].packets)

    def test_chart_json(self):
        d = parse_json(
            {"kind": "chart", "title": "C", "rows": [{"label": "a", "value": 3}], "unit": "s"}
        )
        self.assertIsInstance(d, ChartDiagram)
        self.assertEqual(d.rows[0].value, 3.0)

    def test_bad_kind(self):
        with self.assertRaises(SpecError):
            parse_json({"kind": "pie", "rows": []})


class TestLinkDataclass(unittest.TestCase):
    def test_defaults(self):
        link = Link(src="a", dst="b", label="x")
        self.assertEqual(link.style, "bi")
        self.assertEqual(link.tone, "media")


if __name__ == "__main__":
    unittest.main()
