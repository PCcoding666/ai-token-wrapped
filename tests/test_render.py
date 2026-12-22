"""Synthetic fixtures only. No home-directory scans or network access."""

from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import render_wrapped as renderer  # noqa: E402


def aggregate():
    # Deliberately unordered: the renderer must use chronological order.
    months = {f"2024-{i:02d}": None for i in range(12, 0, -1)}
    months.update({"2024-01": 30, "2024-02": 70})
    return {
        "schema": "token-audit/v1",
        "year": 2024,
        "through": "2024-03-01",
        "machine": "private-device",
        "total_tokens": 100,
        "cache_read_tokens": 45,
        "months": months,
        "days": {"2024-02-29": 70, "2024-01-01": 30},
        "hours": [30] + [0] * 22 + [70],
        "channels": {
            "Pi": {"tokens": 5, "nonzero_events": 1},
            "Codex": {
                "tokens": 95,
                "nonzero_events": 2,
                "models": {"ignored-model": 95},
            },
            "Qoder": {"tokens": 0, "credits": 2.5},
        },
        "diagnostics": {"ignored-metric": 5},
        "sources": {"Pi": ["ignored-path"]},
    }


class Renderer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.audit = self.fixture("audit.json", aggregate())

    def fixture(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_legacy_and_empty(self):
        raw = aggregate()
        del raw["days"], raw["hours"]
        data = renderer.validate(raw)
        self.assertEqual(data["months"], [30, 70] + [None] * 10)
        self.assertIsNone(data["days"])
        self.assertIsNone(data["hours"])
        raw.update(
            total_tokens=0,
            cache_read_tokens=0,
            channels={},
            months=dict.fromkeys(raw["months"]),
        )
        empty = renderer.validate(raw)
        self.assertEqual(empty["tools"], [])
        self.assertEqual(empty["months"], [None] * 12)

    def test_reject_inconsistent_counts(self):
        for changes in (
            {"schema": "other"},
            {"total_tokens": 99},
            {"cache_read_tokens": 101},
            {"cache_read_tokens": True},
            {"cache_read_tokens": 9.5},
            {"cache_read_tokens": float("nan")},
            {"channels": {}},
            {"months": {"2024-01": 100}},
            {"days": {"2024-02-29": 100}},
            {"days": {"2024-01-01": 30, "2024-02-30": 70}},
            {"through": "2024-02-28"},
            {"hours": [100]},
            {"hours": [1] * 24},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                renderer.validate({**aggregate(), **changes})

    def test_private_data_and_dates(self):
        story = self.fixture(
            "story.json",
            {
                "name": "   星羽  ",
                "memories": [
                    {"date": "2024-02-29", "title": " 闰日 ", "body": " 赏月 "},
                    {"date": "2024-01", "title": "元月", "body": "年初"},
                ],
            },
        )
        data = renderer.report_data(self.audit, story=story, comparison=self.audit)
        self.assertFalse(data["share"])
        self.assertEqual(data["days"], aggregate()["days"])
        self.assertEqual(data["hours"], aggregate()["hours"])
        self.assertEqual(data["story"]["name"], "星羽")
        self.assertEqual(data["story"]["memories"][0]["date"], "2024-01")
        self.assertEqual(data["story"]["memories"][1]["body"], "赏月")
        self.assertEqual(data["tools"][0], {"name": "Codex", "events": 2, "tokens": 95})
        self.assertEqual(data["credits"], [{"name": "Qoder", "amount": 2.5}])
        self.assertEqual(
            data["comparison"],
            {"label": "private-device", "total": 100, "through": "2024-03-01"},
        )
        self.assertNotIn("ignored-", json.dumps(data))

    def test_reject_unknown_fields_or_invalid_memories(self):
        item = {"date": "2024-01", "title": "开篇", "body": "试写"}
        invalid = [
            {"prompt": "private"},
            {"name": "a" * 33},
            {"title": "a" * 41},
            {"intro": "a" * 161},
            {"letter": "a" * 601},
            {"memories": [item] * 13},
        ]
        for change in (
            {"date": "2023-12"},
            {"date": "2024-03-02"},
            {"date": "2024-04"},
            {"date": "2024-02-30"},
            {"body": "a" * 261},
            {"title": "a" * 49},
            {"title": "  "},
            {"raw": ["ignored"]},
        ):
            invalid.append({"memories": [{**item, **change}]})
        for case in invalid:
            with self.subTest(case=case), self.assertRaises(ValueError):
                renderer.report_data(
                    self.audit, story=self.fixture("story.json", case), lang="zh"
                )

    def test_default_language_and_story_limits(self):
        for lang, sizes in (("en", (300, 1200, 75, 520)), ("zh", (160, 600, 48, 260))):
            intro, letter, heading, body = sizes
            entry = {"date": "2024-01", "title": "x" * heading, "body": "x" * body}
            story = {
                "name": "x" * 32,
                "title": "x" * 40,
                "intro": "x" * intro,
                "letter": "x" * letter,
                "memories": [entry],
            }
            path = self.fixture("story.json", story)
            data = renderer.report_data(self.audit, lang=lang, story=path)
            self.assertEqual(data["story"], story)
            for field in (
                "name",
                "title",
                "intro",
                "letter",
                "memories.title",
                "memories.body",
            ):
                with self.subTest(lang=lang, field=field):
                    case = deepcopy(story)
                    if field.startswith("memories."):
                        case["memories"][0][field.split(".")[1]] += "x"
                    else:
                        case[field] += "x"
                    with self.assertRaises(ValueError):
                        renderer.report_data(
                            self.audit,
                            lang=lang,
                            story=self.fixture("story.json", case),
                        )
        self.assertEqual(renderer.report_data(self.audit)["lang"], "en")
        with self.assertRaises(ValueError):
            renderer.report_data(self.audit, lang="invalid")

    def test_web_demo_requires_explicit_synthetic_input(self):
        with self.assertRaises(ValueError):
            renderer.report_data(self.audit, web_demo=True)
        raw = aggregate()
        raw["is_demo"] = 1
        with self.assertRaises(ValueError):
            renderer.report_data(self.fixture("not-demo.json", raw), web_demo=True)
        raw["is_demo"] = True
        path = self.fixture("demo.json", raw)
        with self.assertRaises(ValueError):
            renderer.report_data(path, web_demo=True, share=True)
        self.assertFalse(renderer.report_data(path)["webDemo"])
        for lang, suffix in (("en", ""), ("zh", "zh.html")):
            data = renderer.report_data(path, lang=lang, web_demo=True)
            self.assertTrue(data["webDemo"])
            markup = renderer.demo_metadata(data["lang"])
            self.assertIn(
                f'property="og:url" content="https://pccoding666.github.io/ai-token-wrapped/{suffix}"',
                markup,
            )
            self.assertIn('name="twitter:card" content="summary_large_image"', markup)
            self.assertIn(
                'name="twitter:image" content="https://pccoding666.github.io/ai-token-wrapped/social.png"',
                markup,
            )
            self.assertNotIn(data["machine"], markup)

    def test_share_drops_personal_fields_before_serialization(self):
        missing = self.root / "do-not-read.json"
        data = renderer.report_data(
            self.audit,
            share=True,
            title="private-title",
            story=missing,
            comparison=missing,
            estimates=missing,
        )
        self.assertTrue(data["share"])
        self.assertEqual(
            data["tools"],
            [{"name": "Codex", "tokens": 95}, {"name": "Pi", "tokens": 5}],
        )
        self.assertEqual(data["months"][:2], [30, 70])
        for key in ("days", "hours", "machine", "comparison"):
            self.assertIsNone(data[key])
        self.assertEqual(data["story"], {})
        self.assertEqual(data["credits"], [])
        self.assertEqual(data["scenarios"], [])
        self.assertNotIn("private-", json.dumps(data))

    def test_custom_labels_and_coverage(self):
        raw = aggregate()
        raw["channels"]["private-label"] = raw["channels"].pop("Pi")
        raw["diagnostics"]["invalid_json_rows"] = 7
        path = self.fixture("custom.json", raw)
        private = renderer.report_data(path)
        self.assertEqual(len(private["warnings"]), 1)
        self.assertIn("7", private["warnings"][0])
        shared = renderer.report_data(path, share=True)
        self.assertNotIn("private", json.dumps(shared))
        self.assertNotIn("warnings", shared)
        self.assertEqual(shared["tools"][1], {"name": "Other tools", "tokens": 5})
        self.assertIn("Unreadable", private["warnings"][0])
        localized = renderer.report_data(path, lang="zh")
        self.assertIn("无法解析", localized["warnings"][0])
        shared_zh = renderer.report_data(path, lang="zh", share=True)
        self.assertEqual(shared_zh["tools"][1], {"name": "其他工具", "tokens": 5})

    def test_credit_estimates_are_separate(self):
        assumptions = [
            {
                "name": "proxy",
                "tokens_per_credit": 20,
                "source": "https://example.org/",
            },
            {
                "name": "price",
                "usd_per_credit": 1,
                "weights": {"r": 0.5, "w": 0.5},
                "prices_per_million": {"r": 1, "w": 4},
            },
        ]
        path = self.fixture("prices.json", assumptions)
        data = renderer.report_data(self.audit, estimates=path)
        self.assertEqual([s["tokens"] for s in data["scenarios"]], [50, 1_000_000])
        self.assertEqual(data["total"], 100)
        raw = aggregate()
        localized = renderer.report_data(self.audit, estimates=path, lang="zh")
        for i in range(2):
            self.assertNotEqual(
                data["scenarios"][i]["method"], localized["scenarios"][i]["method"]
            )
            self.assertIn("usage", data["scenarios"][i]["method"])
            self.assertIn("实际", localized["scenarios"][i]["method"])
        raw["channels"]["Pi"]["credits"] = 5
        mixed = self.fixture("mixed.json", raw)
        self.assertEqual(len(renderer.report_data(mixed)["credits"]), 2)
        with self.assertRaises(ValueError):
            renderer.report_data(mixed, estimates=path)
        for index, change in [
            (0, {"source": "javascript:alert(1)"}),
            (0, {"source": "https://private@example.org/"}),
            (1, {"weights": {"r": -1, "w": 2}}),
            (1, {"weights": {"r": 0.5, "w": 0}}),
        ]:
            invalid = deepcopy(assumptions)
            invalid[index].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                renderer.report_data(
                    self.audit, estimates=self.fixture("invalid.json", invalid)
                )

    def test_replace_reports_safely(self):
        output = self.root / "nested" / "report.html"
        renderer.save_report(output, "original")
        if os.name == "posix":
            self.assertEqual(output.stat().st_mode & 0o077, 0)
        with patch.object(Path, "replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                renderer.save_report(output, "failed")
        self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(output.read_text(encoding="utf-8"), "original")
        renderer.save_report(output, "更新")
        self.assertEqual(output.read_text(encoding="utf-8"), "更新")

    def test_raw_text_injection_and_placeholder_literals(self):
        for filename in (
            "wrapped.css",
            "art.js",
            "score.js",
            "motion.js",
            "locale.js",
            "demo.js",
            "wrapped.js",
        ):
            (self.root / filename).write_text(filename, encoding="utf-8")
        template = '<script lang="__LANG__" type="application/json">__DATA__</script>__META__/*__CSS__*//*__ART__*//*__SCORE__*//*__MOTION__*//*__LOCALE__*//*__JS__*/'
        (self.root / "wrapped.html").write_text(template, encoding="utf-8")
        payload = "</script><script>alert(1)</script>&\u2028\u2029/*__ART__*/__LANG____META__/*__LOCALE__*/__DATA__\\1"
        with patch.object(renderer, "ASSETS", self.root):
            html = renderer.render({"title": payload})
            zh = renderer.render({"lang": "zh", "webDemo": True, "title": payload})
        self.assertIn('lang="en"', html)
        self.assertIn('lang="zh-CN"', zh)
        self.assertNotIn("twitter:card", html)
        self.assertIn("twitter:card", zh)
        self.assertNotIn("demo.js", html)
        self.assertIn("demo.js", zh)
        self.assertEqual(html.count("</script>"), 1)
        self.assertTrue(
            html.endswith("wrapped.cssart.jsscore.jsmotion.jslocale.jswrapped.js")
        )
        raw_json = html.split(">", 1)[1].split("</script>", 1)[0]
        self.assertFalse(set("<>&\u2028\u2029").intersection(raw_json))
        self.assertEqual(json.loads(raw_json)["title"], payload)


if __name__ == "__main__":
    unittest.main()
