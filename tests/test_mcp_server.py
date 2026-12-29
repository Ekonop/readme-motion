"""MCP wrapper tests. Skipped when the optional mcp extra is not installed."""

import unittest

try:
    from readme_motion.mcp_server import check_svg, list_icons, render_diagram_impl
    from readme_motion.cli import EXAMPLE_CHART, EXAMPLE_FLOW

    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "mcp extra not installed")
class McpServerTests(unittest.TestCase):
    def test_render_flow_dry_run(self):
        result = render_diagram_impl(EXAMPLE_FLOW, write_files=False)
        self.assertEqual(result["diagram"], "arch")
        self.assertEqual([f["theme"] for f in result["files"]], ["dark", "light"])
        self.assertTrue(all(f["check_ok"] for f in result["files"]))
        self.assertIn("<picture>", result["snippet"])

    def test_render_chart_dry_run(self):
        result = render_diagram_impl(EXAMPLE_CHART, write_files=False)
        self.assertEqual(result["kind"], "chart")

    def test_check_svg_text(self):
        result = check_svg(svg_text='<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>')
        self.assertIn("ok", result)

    def test_list_icons(self):
        self.assertIn("server", list_icons()["icons"])


if __name__ == "__main__":
    unittest.main()
