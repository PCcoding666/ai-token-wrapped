#!/usr/bin/env python3
"""Read known local usage ledgers and emit aggregate metadata only."""

import argparse
import datetime as dt
import json
import math
import pathlib
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def number(value):
    """Credits can be fractional. Disallow booleans, NaN and Infinity."""
    if type(value) is int and value >= 0:
        return value
    if type(value) is float and math.isfinite(value) and value >= 0:
        return value
    return 0


def tokens(value):
    n = number(value)
    return int(n) if isinstance(n, int) or n.is_integer() else 0


def safe_model(value):
    if isinstance(value, str) and re.fullmatch(r"[\w.\-:/+()\[\] ]{1,100}", value):
        return value
    return "unknown"


def mapping(value):
    return value if isinstance(value, dict) else {}


def keyable(value):
    if isinstance(value, (str, int, float, type(None))):
        return value
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


class Auditor:
    def __init__(self, home, year, through, tz=None):
        self.home = pathlib.Path(home).resolve()
        self.year = year
        self.through = through
        self.tz = tz
        self.channels = defaultdict(Counter)
        self.months = defaultdict(Counter)
        self.models = defaultdict(Counter)
        self.days = Counter()
        self.hours = [0] * 24
        self.diag = Counter()
        self.sources = {}

    def local_time(self, timestamp):
        """Use the OS offset at each instant if tz is None, including local DST."""
        try:
            if type(timestamp) in (float, int):
                seconds = timestamp / 1000 if timestamp >= 1e12 else timestamp
                return dt.datetime.fromtimestamp(seconds, self.tz)
            if isinstance(timestamp, str):
                instant = dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if instant.tzinfo is None:
                    return instant.replace(tzinfo=self.tz)
                return instant.astimezone(self.tz)
        except (ValueError, OverflowError, OSError):
            pass
        self.diag["invalid_timestamps"] += 1
        return None

    def in_period(self, timestamp):
        instant = self.local_time(timestamp)
        if instant and instant.year == self.year and instant.date() <= self.through:
            return instant
        return None

    def add(
        self,
        channel,
        instant,
        model,
        inp=0,
        out=0,
        read=0,
        write=0,
        credits=0,
        total=None,
    ):
        """All adapters feed one deduplicated, in-period event to every time series."""
        inp, out, read, write = map(tokens, (inp, out, read, write))
        n = inp + out + read + write if total is None else tokens(total)
        if read > n:
            self.diag["cache_read_exceeds_total"] += 1
            read = 0
        self.channels[channel].update(
            tokens=n,
            input_excluding_cache=inp,
            output=out,
            cache_read=read,
            cache_write=write,
            credits=number(credits),
            events=1,
            nonzero_events=int(n > 0),
        )
        if n:
            day = instant.date().isoformat()
            self.months[channel][day[:7]] += n
            self.days[day] += n
            self.hours[instant.hour] += n
            self.models[channel][safe_model(model)] += n

    def files(self, root):
        try:
            directory = (self.home / root).resolve()
            if self.home in directory.parents and directory.is_dir():
                return sorted(directory.rglob("*.jsonl"))
        except (RuntimeError, OSError):
            self.diag["directory_read_errors"] += 1
        return []

    def rows(self, roots, hints):
        paths = set()
        for root in roots:
            for path in self.files(root):
                try:
                    real = path.resolve()
                    if (
                        real in paths
                        or not real.is_relative_to(self.home)
                        or not real.is_file()
                    ):
                        continue
                    paths.add(real)
                    with real.open("rb") as fp:
                        for line in fp:
                            if not any(h in line for h in hints):
                                continue
                            try:
                                row = json.loads(line)
                            except (ValueError, UnicodeError, RecursionError):
                                self.diag["invalid_json_rows"] += 1
                                continue
                            if isinstance(row, dict):
                                yield real, row
                except (RuntimeError, OSError):
                    self.diag["read_errors"] += 1

    def db(self, relative_path):
        try:
            path = (self.home / relative_path).resolve()
            if path.is_relative_to(self.home) and path.is_file():
                return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        except (OSError, RuntimeError):
            self.diag["read_errors"] += 1
        return None

    def codex_labels(self):
        # Thread labels are provisional. Never use the cumulative DB token balance.
        labels = {}
        try:
            connection = self.db(".codex/state_5.sqlite")
            if connection:
                with closing(connection) as db:
                    for path, model in db.execute(
                        "select rollout_path, model from threads"
                    ):
                        if (
                            not isinstance(path, str)
                            or not pathlib.Path(path).is_absolute()
                        ):
                            continue
                        try:
                            real = pathlib.Path(path).resolve()
                            if real.is_relative_to(self.home):
                                labels[real] = model
                                if not real.is_file():
                                    self.diag["codex_missing_rollouts"] += 1
                        except (ValueError, RuntimeError, OSError):
                            self.diag["read_errors"] += 1
        except sqlite3.Error:
            self.diag["codex_state_schema_unavailable"] += 1
        return labels

    def codex(self):
        roots = [".codex/sessions", ".codex/archived_sessions"]
        self.sources["Codex"] = roots
        labels = self.codex_labels()
        seen = set()
        current_path = None
        fields = (
            "input_tokens",
            "cached_input_tokens",
            "cache_write_input_tokens",
            "output_tokens",
            "reasoning_output_tokens",
            "total_tokens",
        )
        for path, row in self.rows(roots, (b'"token_count"', b'"session_meta"')):
            if path != current_path:
                current_path = path
                prev = fork_ts = None
                self.diag["codex_files"] += 1
            payload = mapping(row.get("payload"))
            timestamp = row.get("timestamp")
            if row.get("type") == "session_meta":
                if payload.get("forked_from_id") or payload.get("parent_thread_id"):
                    fork_ts = timestamp
                continue
            if payload.get("type") != "token_count":
                continue
            info = mapping(payload.get("info"))
            cumulative = tokens(
                mapping(info.get("total_token_usage")).get("total_tokens")
            )
            usage = mapping(info.get("last_token_usage"))
            values = tuple(tokens(usage.get(k)) for k in fields)
            inp, read, write, out, _, total = values
            if not total or not cumulative:
                continue
            if fork_ts and timestamp == fork_ts:
                self.diag["codex_fork_copied_events"] += 1
                prev = cumulative
                continue
            # Track the previous balance even across a year boundary.
            if prev == cumulative:
                self.diag["codex_same_cumulative_repeats"] += 1
                continue
            if prev is not None and cumulative > prev and cumulative - prev != total:
                self.diag["codex_delta_mismatch"] += 1
            if prev is None and cumulative > total:
                self.diag["codex_inherited_initial_balance"] += 1
            prev = cumulative
            instant = self.in_period(timestamp)
            if not instant:
                continue
            key = (timestamp, cumulative, values)
            if key in seen:
                self.diag["codex_cross_file_duplicates"] += 1
                continue
            seen.add(key)
            self.add(
                "Codex",
                instant,
                labels.get(path),
                max(0, inp - read - write),
                out,
                read,
                write,
                total=total,
            )

    def anthropic_style(self, channel, roots):
        self.sources[channel] = roots
        records = {}
        for _, row in self.rows(roots, (b'"usage"',)):
            msg = mapping(row.get("message"))
            if row.get("type") != "assistant" or msg.get("role") != "assistant":
                continue
            usage = mapping(msg.get("usage"))
            instant = self.in_period(row.get("timestamp"))
            if not instant or not usage:
                continue
            if channel == "Qoder":
                key = (
                    row.get("requestId")
                    or row.get("request_id")
                    or row.get("requestTokenAnchor")
                    or msg.get("id")
                    or row.get("uuid")
                )
            else:
                key = msg.get("id") or row.get("requestId") or row.get("uuid")
            if not key:
                self.diag[channel + "_missing_id"] += 1
                continue
            key = keyable(key)
            counts = tuple(
                tokens(usage.get(k))
                for k in (
                    "input_tokens",
                    "output_tokens",
                    "cache_read_input_tokens",
                    "cache_creation_input_tokens",
                )
            )
            credit = number(usage.get("credits"))
            # Streaming and tool blocks may repeat a partial usage snapshot.
            score = (sum(counts), credit)
            if key in records:
                self.diag[channel + "_duplicate_rows"] += 1
                if score <= records[key][0]:
                    continue
            records[key] = (score, instant, safe_model(msg.get("model")), counts)
        for (_, credit), instant, model, counts in records.values():
            self.add(channel, instant, model, *counts, credits=credit)

    def pi(self):
        roots = [".pi/agent/sessions"]
        self.sources["Pi"] = roots
        seen = set()
        for _, row in self.rows(roots, (b'"usage"',)):
            msg = mapping(row.get("message"))
            usage = mapping(msg.get("usage"))
            if msg.get("role") != "assistant" or not usage:
                continue
            timestamp = row.get("timestamp") or msg.get("timestamp")
            instant = self.in_period(timestamp)
            key = keyable(msg.get("responseId") or (timestamp, row.get("id")))
            if not instant or key in seen:
                continue
            seen.add(key)
            self.add(
                "Pi",
                instant,
                msg.get("model"),
                usage.get("input"),
                usage.get("output"),
                usage.get("cacheRead"),
                usage.get("cacheWrite"),
                total=usage.get("totalTokens"),
            )

    def agy(self):
        roots = [
            ".gemini/antigravity-cli/brain",
            ".gemini/antigravity/brain",
            "Library/Application Support/Orca/agy-sessions",
        ]
        self.sources["Antigravity"] = roots
        seen = set()
        for _, row in self.rows(roots, (b'"input_tokens"',)):
            if row.get("type") != "PLANNER_RESPONSE":
                continue
            timestamp = row.get("created_at")
            instant = self.in_period(timestamp)
            if not instant:
                continue
            # In the known planner schema, input excludes cache reads.
            counts = tuple(
                tokens(row.get(k))
                for k in ("input_tokens", "output_tokens", "cache_read_tokens")
            )
            model = row.get("model")
            key = (timestamp, keyable(row.get("step_index")), keyable(model), *counts)
            if key in seen:
                self.diag["agy_duplicate_steps"] += 1
                continue
            seen.add(key)
            self.add("Antigravity", instant, model, *counts)

    def workbuddy(self):
        seen = {}
        for channel, root in [
            ("WorkBuddy", ".workbuddy-ai/projects"),
            ("CodeBuddy", ".codebuddy/projects"),
        ]:
            self.sources[channel] = [root]
            for _, row in self.rows([root], (b'"rawUsage"',)):
                data = mapping(row.get("providerData"))
                usage = mapping(data.get("rawUsage"))
                total = tokens(usage.get("total_tokens"))
                instant = self.in_period(row.get("timestamp"))
                if not total or not instant:
                    continue
                trace = data.get("traceId")
                keys = (
                    data.get("conversationRequestId"),
                    data.get("messageId"),
                    data.get("stepSeq"),
                )
                if not trace and not any(keys):
                    self.diag[channel + "_missing_trace"] += 1
                    continue
                key = ("trace", keyable(trace)) if trace else (channel, keyable(keys))
                if key in seen:
                    self.diag["buddy_duplicate_response"] += 1
                    if total <= seen[key][-1]:
                        continue
                inp = tokens(usage.get("prompt_tokens"))
                details = mapping(usage.get("prompt_tokens_details"))
                read = tokens(
                    usage.get("prompt_cache_hit_tokens") or details.get("cached_tokens")
                )
                model = data.get("requestModelName") or data.get("model")
                seen[key] = (
                    channel,
                    instant,
                    model,
                    max(0, inp - read),
                    tokens(usage.get("completion_tokens")),
                    read,
                    total,
                )
        for channel, instant, model, inp, out, read, total in seen.values():
            self.add(channel, instant, model, inp, out, read, total=total)

    def grok(self):
        roots = [".grok/sessions"]
        self.sources["Grok"] = roots
        sessions = defaultdict(set)
        fields = (
            "totalTokens",
            "inputTokens",
            "outputTokens",
            "cachedReadTokens",
            "cacheCreationTokens",
        )
        for path, row in self.rows(roots, (b'"usage"',)):
            params = mapping(row.get("params"))
            usage = mapping(mapping(params.get("update")).get("usage"))
            if not tokens(usage.get("totalTokens")):
                continue
            timestamp = row.get("timestamp_us") or row.get("timestamp")
            if type(timestamp) not in (int, float) or not 0 < timestamp < 1e18:
                self.diag["invalid_timestamps"] += 1
                continue
            if timestamp >= 1e15:
                timestamp /= 1e6
            elif timestamp >= 1e12:
                timestamp /= 1e3
            key = keyable(params.get("sessionId") or str(path))
            sessions[key].add((timestamp, tuple(tokens(usage.get(k)) for k in fields)))
        for events in sessions.values():
            prev = (0,) * len(fields)
            for timestamp, values in sorted(events):
                # Difference before filtering, so December doesn't count again in January.
                if values[0] < prev[0]:
                    prev = (0,) * len(fields)
                    self.diag["grok_cumulative_resets"] += 1
                n, inp, out, read, write = [max(0, b - a) for a, b in zip(prev, values)]
                prev = values
                instant = self.in_period(timestamp)
                if n and instant:
                    self.add(
                        "Grok",
                        instant,
                        None,
                        max(0, inp - read - write),
                        out,
                        read,
                        write,
                        total=n,
                    )

    def sql_sources(self):
        for channel, path, query in [
            (
                "Hermes",
                ".hermes/state.db",
                "select started_at,model,input_tokens,output_tokens,cache_read_tokens,cache_write_tokens from sessions",
            ),
            (
                "OpenCode",
                ".local/share/opencode/opencode.db",
                """select time_created, json_extract(data, '$.modelID'), json_extract(data, '$.tokens')
                from message where case when json_valid(data) then json_extract(data, '$.role') end = 'assistant'""",
            ),
        ]:
            self.sources[channel] = [path]
            try:
                connection = self.db(path)
                if connection is None:
                    continue
                with closing(connection) as db:
                    for timestamp, model, *rest in db.execute(query):
                        instant = self.in_period(timestamp)
                        if not instant:
                            continue
                        if channel == "Hermes":
                            self.add(channel, instant, model, *rest)
                            continue
                        try:
                            usage = mapping(json.loads(rest[0])) if rest[0] else {}
                        except (TypeError, ValueError, RecursionError):
                            self.diag["OpenCode_invalid_usage"] += 1
                            continue
                        cache = mapping(usage.get("cache"))
                        self.add(
                            channel,
                            instant,
                            model,
                            usage.get("input"),
                            usage.get("output"),
                            cache.get("read"),
                            cache.get("write"),
                            total=usage.get("total"),
                        )
            except sqlite3.Error:
                self.diag[channel + "_schema_unavailable"] += 1

    def run(self, label):
        self.codex()
        self.anthropic_style("Claude Code", [".claude/projects"])
        self.anthropic_style("Qoder", [".qoder/projects"])
        self.pi()
        self.agy()
        self.workbuddy()
        self.grok()
        self.sql_sources()

        totals = Counter()
        for monthly in self.months.values():
            totals.update(monthly)
        total = sum(data["tokens"] for data in self.channels.values())
        months = {
            f"{self.year:04d}-{i:02d}": totals.get(f"{self.year:04d}-{i:02d}")
            for i in range(1, 13)
        }
        observed = (
            sum(v or 0 for v in months.values()),
            sum(self.days.values()),
            sum(self.hours),
        )
        if any(n != total for n in observed):
            raise ValueError("Channel, month, day and hour totals must agree")
        return {
            "schema": "token-audit/v1",
            "machine": label,
            "year": self.year,
            "through": self.through.isoformat(),
            "timezone": str(self.tz) if self.tz is not None else "local",
            "total_tokens": total,
            "cache_read_tokens": sum(
                data["cache_read"] for data in self.channels.values()
            ),
            "months": months,
            "days": dict(sorted(self.days.items())),
            "hours": self.hours,
            "channels": {
                name: {
                    **data,
                    "months": self.months[name],
                    "models": dict(self.models[name].most_common(20)),
                }
                for name, data in self.channels.items()
            },
            "sources": self.sources,
            "diagnostics": self.diag,
            "coverage": {
                "unknown_or_unquantified": [
                    "Cursor (unless separate verified usage ledger exists)",
                    "OpenClaw (session window totals are not full request history)",
                    "Other clients, machines and cloud-only sessions",
                    "Qoder credits-only records are not zero usage",
                    "Missing/unsupported/rotated logs",
                ],
                "notes": [
                    "Codex model labels may differ from the actual request. Fork detection requires timestamp and schema evidence. Database cumulative totals are excluded.",
                    "Hermes is attributed by session start. Provider cache conventions vary. The Antigravity adapter assumes input excludes cache reads.",
                    "CC Switch imports and duplicate historical caches are not separately added. Token counts include cache reads and do not represent money or compute.",
                    "Source schemas can change. Treat zero/missing sources as unquantified until inspected. No external pricing is assumed.",
                ],
            },
        }


def save_aggregate(path, data):
    """Atomically replace the requested output with a private file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    pending = pathlib.Path(temp.name)
    try:
        with temp:
            json.dump(data, temp, ensure_ascii=False, indent=2, allow_nan=False)
            temp.write("\n")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=pathlib.Path, default=pathlib.Path.home())
    parser.add_argument(
        "--year", type=int, help="Defaults to the year of the cutoff or today"
    )
    parser.add_argument(
        "--through", type=dt.date.fromisoformat, help="Inclusive cutoff, YYYY-MM-DD"
    )
    parser.add_argument(
        "--timezone",
        help="IANA name, e.g. Asia/Singapore. Defaults to system local time",
    )
    parser.add_argument("--machine", default="Local machine")
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args()
    try:
        # UTC also works on hosts without a system IANA database.
        tz = None
        if args.timezone:
            tz = dt.timezone.utc if args.timezone == "UTC" else ZoneInfo(args.timezone)
    except (ValueError, ZoneInfoNotFoundError):
        parser.error(
            "Unknown --timezone. Choose an installed IANA zone or omit for local time."
        )
    today = dt.datetime.now(tz).date()
    year = args.year if args.year is not None else (args.through or today).year
    if not 1 <= year <= 9999:
        parser.error("--year must be a valid calendar year")
    through = args.through or min(today, dt.date(year, 12, 31))
    if through.year != year:
        parser.error("--through must be inside --year")
    if not args.home.is_dir():
        parser.error("Home path unavailable. Do not substitute another machine.")

    if args.out.exists() and args.out.suffix.lower() in {".jsonl", ".sqlite", ".db"}:
        parser.error(
            "Choose a separate JSON output path to avoid overwriting a ledger."
        )
    result = Auditor(args.home, year, through, tz).run(
        args.machine.strip()[:100] or "Local machine"
    )
    try:
        save_aggregate(args.out, result)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("Wrote aggregate:", args.out, "tokens:", result["total_tokens"])


if __name__ == "__main__":
    main()
