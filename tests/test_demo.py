"""The public demos must be generated exclusively from the checked-in examples."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_wrapped as renderer  # noqa: E402


class Example(unittest.TestCase):
    def test_public_html_uses_demo(self):
        audit = ROOT / "examples/demo.audit.json"
        self.assertTrue(renderer.report_data(audit, share=True)["demo"])
        for lang, story, filename in (
            ("en", "demo.en.story.json", "index.html"),
            ("zh", "demo.story.json", "zh.html"),
        ):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as tmp:
                fixture = ROOT / "examples" / story
                data = renderer.report_data(
                    audit, story=fixture, lang=lang, web_demo=True
                )
                self.assertTrue(data["demo"])
                self.assertTrue(data["webDemo"])
                self.assertEqual(data["lang"], lang)
                self.assertEqual(data["total"], 618704700)
                self.assertEqual(len(data["story"]["memories"]), 4)
                output = Path(tmp) / filename
                subprocess.run(
                    [
                        sys.executable,
                        ROOT / "scripts/render_wrapped.py",
                        audit,
                        "--story",
                        fixture,
                        "--lang",
                        lang,
                        "--web-demo",
                        "--out",
                        output,
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                )
                self.assertTrue(
                    output.read_bytes() == (ROOT / "docs" / filename).read_bytes(),
                    f"Regenerate docs/{filename} from {story} with --web-demo --lang {lang}",
                )


if __name__ == "__main__":
    unittest.main()
