"""The public demo must be generated exclusively from the checked-in examples."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_wrapped as renderer  # noqa: E402


class Example(unittest.TestCase):
    def test_public_html_uses_demo(self):
        audit = ROOT / "examples/demo.audit.json"
        data = renderer.report_data(audit, story=ROOT / "examples/demo.story.json")
        self.assertTrue(data["demo"])
        self.assertTrue(renderer.report_data(audit, share=True)["demo"])
        self.assertEqual(data["total"], 618704700)
        self.assertEqual(len(data["story"]["memories"]), 4)
        expected = renderer.render(data)
        actual = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertTrue(
            expected == actual, "Regenerate docs/index.html from the demo fixtures"
        )
