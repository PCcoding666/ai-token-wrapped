"""CLI integration tests. Every scan is confined to a synthetic home directory."""

import datetime as dt
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = pathlib.Path(__file__).resolve().parents[1]


def token(ts, total, last):
    return {
        "timestamp": ts,
        "type": "event_msg",
        "payload": {
            "type": "token_count",
            "info": {
                "total_token_usage": {"total_tokens": total},
                "last_token_usage": {
                    "input_tokens": last - 10,
                    "output_tokens": 10,
                    "cached_input_tokens": max(0, last - 20),
                    "total_tokens": last,
                },
            },
        },
    }


def message(ts, msg_id, **usage):
    return {
        "timestamp": ts,
        "type": "assistant",
        "message": {
            "role": "assistant",
            "id": msg_id,
            "usage": usage,
            "model": "synthetic",
            "content": "PRIVATE_FIXTURE",
        },
    }


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name) / "home"
        self.home.mkdir()
        self.out = self.home / "aggregate.json"

    def dump(self, location, *rows):
        path = self.home / location
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )
        return path

    def audit(self, *flags, through="2026-12-22", local_zone=None):
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/audit.py"),
                "--home",
                str(self.home),
                "--year",
                "2026",
                "--through",
                through,
                "--out",
                str(self.out),
                *(("--timezone", "UTC") if not flags and local_zone is None else ()),
                *flags,
            ],
            env={**os.environ, "TZ": local_zone or "UTC"},
            check=True,
            capture_output=True,
        )
        if os.name == "posix":
            self.assertEqual(self.out.stat().st_mode & 0o077, 0)
        raw = self.out.read_text(encoding="utf-8")
        self.assertNotIn("PRIVATE_FIXTURE", raw)
        result = json.loads(raw)
        self.assertEqual(result["schema"], "token-audit/v1")
        self.assertEqual(len(result["hours"]), 24)
        self.assertTrue(all(type(n) is int and n >= 0 for n in result["hours"]))
        self.assertTrue(all(type(n) is int and n > 0 for n in result["days"].values()))
        total = result["total_tokens"]
        self.assertEqual(total, sum(result["hours"]))
        self.assertEqual(total, sum(result["days"].values()))
        self.assertEqual(total, sum(c["tokens"] for c in result["channels"].values()))
        self.assertEqual(len(result["months"]), 12)
        for month, n in result["months"].items():
            self.assertEqual(
                n or 0,
                sum(v for day, v in result["days"].items() if day.startswith(month)),
            )
        return result

    def test_usage_and_fork(self):
        t = "2026-01-10T00:00:00Z"
        f = "2026-01-11T00:00:00Z"
        a = token(t, 100, 100)
        b = token("2026-01-10T00:01:00Z", 200, 100)
        self.dump(".codex/sessions/main.jsonl", a, b, b)
        self.dump(".codex/archived_sessions/copied.jsonl", a, b)
        self.dump(
            ".codex/sessions/fork.jsonl",
            {
                "type": "session_meta",
                "timestamp": f,
                "payload": {"forked_from_id": "PRIVATE_FIXTURE"},
            },
            token(f, 200, 100),
            token("2026-01-11T04:02:00Z", 250, 50),
        )
        partial = message(t, "m1", input_tokens=10, output_tokens=1)
        complete = message(
            t,
            "m1",
            input_tokens=10,
            output_tokens=5,
            cache_read_input_tokens=80,
            cache_creation_input_tokens=5,
        )
        self.dump(".claude/projects/a.jsonl", partial, complete, complete)
        q = message(t, "q1", credits=2)
        self.dump(".qoder/projects/a.jsonl", q, q)
        pi = message(t, "p1", input=10, output=10, cacheRead=30, totalTokens=50)
        pi["message"]["responseId"] = "pi-response"
        self.dump(".pi/agent/sessions/a.jsonl", pi, pi)

        result = self.audit()
        self.assertEqual(result["total_tokens"], 400)
        self.assertEqual(result["days"], {"2026-01-10": 350, "2026-01-11": 50})
        self.assertEqual(result["hours"][4], 50)
        channels = result["channels"]
        self.assertEqual(channels["Codex"]["tokens"], 250)
        self.assertEqual(channels["Claude Code"]["tokens"], 100)
        self.assertEqual(channels["Qoder"]["credits"], 2)
        self.assertEqual(channels["Pi"]["tokens"], 50)
        self.assertIsNone(result["months"]["2026-02"])
        self.assertEqual(result["diagnostics"]["codex_fork_copied_events"], 1)
        html = self.home / "report.html"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/render_wrapped.py"),
                str(self.out),
                "--out",
                str(html),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        content = html.read_text(encoding="utf-8")
        self.assertRegex(content, r'"total":\s*400\b')
        self.assertNotIn("PRIVATE_FIXTURE", content)

    def test_refuse_ledger_overwrite(self):
        path = self.dump(
            ".codex/sessions/main.jsonl", token("2026-01-02T01:00:00", 40, 40)
        )
        original = path.read_bytes()
        self.out = path
        with self.assertRaises(subprocess.CalledProcessError) as err:
            self.audit()
        self.assertIn(b"overwriting a ledger", err.exception.stderr)
        self.assertEqual(path.read_bytes(), original)

    def test_empty_and_credits_only_have_no_active_days(self):
        result = self.audit()
        self.assertEqual(result["channels"], {})
        self.assertEqual(result["days"], {})
        self.assertEqual(result["hours"], [0] * 24)
        self.dump(
            ".qoder/projects/a.jsonl", message("2026-06-11T14:30:00", "q1", credits=1.5)
        )
        result = self.audit()
        self.assertEqual(result["channels"]["Qoder"]["credits"], 1.5)
        self.assertIsNone(result["months"]["2026-06"])
        self.assertEqual(result["days"], {})
        self.assertEqual(result["hours"], [0] * 24)

    def test_explicit_timezone_boundary_and_inherited_balance(self):
        try:
            ZoneInfo("Asia/Singapore")
        except ZoneInfoNotFoundError:
            self.skipTest("IANA zone data unavailable")
        self.dump(
            ".codex/sessions/main.jsonl",
            token("2025-12-31T15:59:59Z", 1000, 40),
            token("2025-12-31T16:00:00Z", 1000, 40),
            token("2025-12-31T16:10:00Z", 1100, 100),
            token("2026-01-01T15:59:59Z", 1150, 50),
            token("2026-01-01T16:00:00Z", 1250, 100),
        )
        self.dump(
            ".codex/sessions/inherited.jsonl", token("2026-01-01T01:00:00", 8000, 40)
        )
        result = self.audit("--timezone", "Asia/Singapore", through="2026-01-01")
        self.assertEqual(result["timezone"], "Asia/Singapore")
        self.assertEqual(result["days"], {"2026-01-01": 190})
        self.assertEqual(result["hours"], [100, 40] + [0] * 21 + [50])
        self.assertEqual(result["diagnostics"]["codex_inherited_initial_balance"], 2)

    @unittest.skipUnless(hasattr(time, "tzset"), "System TZ overrides unavailable")
    def test_local_uses_dst_at_each_event(self):
        self.dump(
            ".claude/projects/log.jsonl",
            message("2026-01-11T04:00:00Z", "w", output_tokens=61),
            message("2026-07-11T04:00:00Z", "s", output_tokens=79),
        )
        result = self.audit(local_zone="EST5EDT,M3.2.0,M11.1.0")
        self.assertEqual(result["timezone"], "local")
        self.assertEqual(result["days"], {"2026-01-10": 61, "2026-07-11": 79})
        self.assertEqual(result["hours"][23], 61)
        self.assertEqual(result["hours"][0], 79)

    def test_agent_copies_and_grok_deltas(self):
        t = "2026-01-10T12:00:00Z"
        event = {
            "created_at": t,
            "type": "PLANNER_RESPONSE",
            "step_index": 1,
            "input_tokens": 10,
            "cache_read_tokens": 50,
            "output_tokens": 5,
        }
        self.dump(".gemini/antigravity/brain/main.jsonl", event)
        self.dump("Library/Application Support/Orca/agy-sessions/copy.jsonl", event)
        response = {
            "timestamp": t,
            "providerData": {
                "traceId": "trace",
                "rawUsage": {
                    "prompt_tokens": 50,
                    "completion_tokens": 10,
                    "prompt_tokens_details": {"cached_tokens": 10},
                    "total_tokens": 60,
                },
            },
        }
        self.dump(".workbuddy-ai/projects/log.jsonl", response, response)
        self.dump(".codebuddy/projects/log.jsonl", response)

        def snapshot(year, second, count):
            epoch = dt.datetime(
                year, 1, 1, 18, 0, second, tzinfo=dt.timezone.utc
            ).timestamp()
            return {
                "timestamp_us": int(epoch * 1e6),
                "params": {
                    "sessionId": "a",
                    "update": {"usage": {"totalTokens": count}},
                },
            }

        old, new, reset = (
            snapshot(2025, 0, 100),
            snapshot(2026, 1, 145),
            snapshot(2026, 2, 10),
        )
        self.dump(".grok/sessions/log.jsonl", new, old, reset, new)
        result = self.audit()
        self.assertEqual(result["days"], {"2026-01-01": 55, "2026-01-10": 125})
        self.assertEqual(result["hours"][12], 125)
        self.assertEqual(result["hours"][18], 55)
        self.assertEqual(result["cache_read_tokens"], 60)
        self.assertEqual(result["diagnostics"]["grok_cumulative_resets"], 1)

    def test_sqlite_usage_and_malformed_rows(self):
        ts = dt.datetime(2026, 2, 12, 17, tzinfo=dt.timezone.utc).timestamp()
        hermes = self.home / ".hermes/state.db"
        hermes.parent.mkdir()
        with closing(sqlite3.connect(hermes)) as db, db:
            db.execute(
                "CREATE TABLE sessions(started_at,model,input_tokens,output_tokens,cache_read_tokens,cache_write_tokens)"
            )
            db.execute(
                "INSERT INTO sessions VALUES(?, 'synthetic', 20, 5, 10, 5)", (ts,)
            )
        opencode = self.home / ".local/share/opencode/opencode.db"
        opencode.parent.mkdir(parents=True)
        with closing(sqlite3.connect(opencode)) as db, db:
            db.execute("CREATE TABLE message(time_created, data)")
            db.execute("INSERT INTO message VALUES(?, 'broken')", (ts,))
            data = {
                "role": "assistant",
                "tokens": {"input": 4, "output": 5, "cache": {"read": 3}},
            }
            db.execute("INSERT INTO message VALUES(?,?)", (ts * 1000, json.dumps(data)))
        self.dump(".grok/sessions/log.jsonl", {"params": {"update": ["usage"]}})
        self.dump(
            ".pi/agent/sessions/log.jsonl",
            message("bad timestamp", "p", totalTokens=10),
            message(ts, "overflow", totalTokens=8, cacheRead=90),
        )
        path = self.dump(
            ".claude/projects/log.jsonl",
            message(ts, "c", input_tokens=0.5, output_tokens=True),
        )
        with path.open("ab") as stream:
            stream.write(b'{"usage":')
        result = self.audit()
        self.assertEqual(result["days"], {"2026-02-12": 60})
        self.assertEqual(result["hours"][17], 60)
        self.assertEqual(result["cache_read_tokens"], 13)
        self.assertEqual(result["diagnostics"]["cache_read_exceeds_total"], 1)
        self.assertEqual(result["diagnostics"]["invalid_timestamps"], 1)
        self.assertEqual(result["diagnostics"]["invalid_json_rows"], 1)

    @unittest.skipIf(os.name == "nt", "Symlink privileges may be unavailable")
    def test_skip_symlinked_ledgers_outside_home(self):
        outside = self.home.parent / "outside"
        outside.mkdir()
        (outside / "log.jsonl").write_text(
            json.dumps(token("2026-01-11T01:00:00Z", 100, 100))
        )
        (self.home / ".codex").mkdir()
        (self.home / ".codex/sessions").symlink_to(outside, target_is_directory=True)
        dbfile = outside / "state.db"
        with closing(sqlite3.connect(dbfile)) as db, db:
            db.execute(
                "CREATE TABLE sessions(started_at,model,input_tokens,output_tokens,cache_read_tokens,cache_write_tokens)"
            )
            db.execute(
                "INSERT INTO sessions VALUES('2026-02-01', 'synthetic', 20, 5, 10, 5)"
            )
        (self.home / ".hermes").mkdir()
        (self.home / ".hermes/state.db").symlink_to(dbfile)
        self.assertEqual(self.audit()["channels"], {})


if __name__ == "__main__":
    unittest.main()
