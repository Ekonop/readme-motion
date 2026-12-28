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
        self.assertIsNone(d.lower_better)

    def test_chart_json_lower_better(self):
        rows = [{"label": "a", "value": 3}]
        self.assertIs(parse_json({"kind": "chart", "rows": rows, "lower_better": True}).lower_better, True)
        self.assertIs(parse_json({"kind": "chart", "rows": rows, "lower_better": "false"}).lower_better, False)

    def test_bad_kind(self):
        with self.assertRaises(SpecError):
            parse_json({"kind": "pie", "rows": []})


COMMENTED_FLOW = """
diagram flow
name arch                      # file stem
title Edge Gateway             # <title> element
desc One sentence.             # alt text
band Private network           # band caption
accent #38bdf8                 # single accent
speed 1.5                      # animation speed multiplier
node a "Any Browser" col=0 icon=browser tag="no install"   # inline node comment
  item "C# runtime"            # hash inside quotes
node b "B" col=1
link a b "Public HTTPS" sub=":443" style=bi tone=signal   # trailing link comment
"""


class TestComments(unittest.TestCase):
    def test_inline_comments_are_stripped(self):
        d = parse_dsl(COMMENTED_FLOW)
        self.assertEqual(d.name, "arch")
        self.assertEqual(d.title, "Edge Gateway")
        self.assertEqual(d.desc, "One sentence.")
        self.assertEqual(d.band, "Private network")
        self.assertEqual(d.accent, "#38bdf8")
        self.assertEqual(d.speed, 1.5)
        self.assertEqual(d.nodes[0].tag, "no install")
        self.assertEqual(d.nodes[0].items, ["C# runtime"])
        self.assertEqual(d.links[0].label, "Public HTTPS")
        self.assertEqual(d.links[0].sub, ":443")

    def test_full_line_comments_still_ignored(self):
        d = parse_dsl(
            "diagram flow\n# a full line comment\nname x\ntitle X\ndesc D\n"
            'node a "A" col=0\nnode b "B" col=1\nlink a b "go"\n'
        )
        self.assertEqual(d.name, "x")
        self.assertEqual(d.title, "X")

    def test_hash_without_whitespace_is_kept(self):
        d = parse_dsl('diagram flow\nname x\ntitle X\ndesc Built on C# and F#\nnode a "A" col=0\n')
        self.assertEqual(d.desc, "Built on C# and F#")

    def test_quoted_hash_is_kept(self):
        d = parse_dsl(
            'diagram flow\nname x\ntitle "Issue #42: fix" # real comment\n'
            'desc d\nnode a "A" col=0\n'
        )
        self.assertEqual(d.title, "Issue #42: fix")

    def test_second_hash_token_after_accent_is_comment(self):
        d = parse_dsl("diagram flow\nname x\ntitle X\ndesc d\naccent #38bdf8 #abc\nnode a \"A\" col=0\n")
        self.assertEqual(d.accent, "#38bdf8")

    def test_chart_lower_better_tristate(self):
        base = 'diagram chart\nname c\ntitle T\ndesc d\nrow "a" 1\n'
        self.assertIsNone(parse_dsl(base).lower_better)
        self.assertIs(parse_dsl(base + "lower_better true   # lowest wins\n").lower_better, True)
        self.assertIs(parse_dsl(base + "lower_better false\n").lower_better, False)


class TestLinkDataclass(unittest.TestCase):
    def test_defaults(self):
        link = Link(src="a", dst="b", label="x")
        self.assertEqual(link.style, "bi")
        self.assertEqual(link.tone, "media")


if __name__ == "__main__":
    unittest.main()
