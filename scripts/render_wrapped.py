#!/usr/bin/env python3
"""Render a self-contained annual recap from a token-audit/v1 aggregate."""

import argparse
from collections import Counter
from datetime import date
import json
import math
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"
DEFAULT_TITLE = "AI Token Wrapped"
KNOWN_TOOLS = {
    "Codex",
    "Claude Code",
    "Pi",
    "Antigravity",
    "WorkBuddy",
    "CodeBuddy",
    "Hermes",
    "Grok",
    "OpenCode",
    "Qoder",
}
LANGUAGES = ("en", "zh")
COVERAGE_FIELDS = {
    "en": {
        "codex_missing_rollouts": "Missing Codex log files",
        "invalid_json_rows": "Unreadable log entries",
        "read_errors": "Files that could not be read",
        "directory_read_errors": "Directories that could not be read",
        "invalid_timestamps": "Invalid timestamps",
        "cache_read_exceeds_total": "Inconsistent cache reads excluded",
        "codex_delta_mismatch": "Codex requests with mismatched usage counters",
    },
    "zh": {
        "codex_missing_rollouts": "Codex 索引中找不到的日志文件",
        "invalid_json_rows": "无法解析的日志行",
        "read_errors": "读取失败的文件",
        "directory_read_errors": "读取失败的目录",
        "invalid_timestamps": "无法解析的时间",
        "cache_read_exceeds_total": "缓存读数异常且已剔除该读数的记录",
        "codex_delta_mismatch": "Codex 增量与单次用量不一致的记录",
    },
}


def add_language_option(parser):
    parser.add_argument(
        "--lang",
        choices=LANGUAGES,
        default="en",
        help="Interface language (default: en). Story text is used as written.",
    )


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in {path.name} at line {exc.lineno}, column {exc.colno}"
        ) from exc


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, field):
    check(
        type(value) in (int, float) and 0 <= value <= 2**53 - 1,
        f"{field} must be between 0 and the browser’s maximum safe integer",
    )
    return value


def count(value, field):
    value = number(value, field)
    check(int(value) == value, f"{field} must be an integer")
    return int(value)


def text(value, field, limit):
    check(
        isinstance(value, str) and value.strip(), f"{field} must be a nonempty string"
    )
    value = value.strip()
    check(len(value) <= limit, f"{field} must be at most {limit} characters")
    return value


def iso_day(value, year, field):
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be a valid YYYY-MM-DD date") from None
    check(
        day.isoformat() == value and day.year == year,
        f"{field} must be a YYYY-MM-DD date in the report year",
    )
    return value


def read_story(path, year, through, lang="en"):
    if not path:
        return {}
    raw = load(path)
    intro, letter, heading, body = (
        (300, 1200, 75, 520) if lang == "en" else (160, 600, 48, 260)
    )
    limits = {"name": 32, "title": 40, "intro": intro, "letter": letter}
    check(
        isinstance(raw, dict) and set(raw) <= {*limits, "memories"},
        "Story fields can only be name, title, intro, letter and memories",
    )
    result = {k: text(raw[k], k, limit) for k, limit in limits.items() if k in raw}
    if "memories" in raw:
        memories = raw["memories"]
        check(
            isinstance(memories, list) and len(memories) <= 12,
            "memories must be an array of at most 12 entries",
        )
        clean = []
        for i, item in enumerate(memories, 1):
            field = f"Memory {i}"
            check(
                isinstance(item, dict) and set(item) == {"date", "title", "body"},
                f"{field} must have exactly three fields: date, title and body",
            )
            when = text(item["date"], f"{field} date", 10)
            start = iso_day(when + "-01" if len(when) == 7 else when, year, field)
            check(start <= through, f"{field} is after the report cutoff")
            clean.append(
                {
                    "date": when,
                    "title": text(item["title"], f"{field} title", heading),
                    "body": text(item["body"], f"{field} body", body),
                }
            )
        result["memories"] = sorted(clean, key=lambda item: item["date"])
    return result


def validate(raw):
    check(
        isinstance(raw, dict) and raw.get("schema") == "token-audit/v1",
        "Expected a token-audit/v1 aggregate JSON file. Do not supply raw logs.",
    )
    year = count(raw.get("year"), "year")
    through = iso_day(raw.get("through"), year, "through")
    total = count(raw.get("total_tokens"), "total_tokens")
    cache = count(raw.get("cache_read_tokens"), "cache_read_tokens")
    check(cache <= total, "Cache reads exceed total tokens. Check the source counters.")

    keys = [f"{year:04d}-{i:02d}" for i in range(1, 13)]
    months = raw.get("months")
    check(
        isinstance(months, dict) and set(months) == set(keys),
        "months must have 12 YYYY-MM keys. Use null for missing months.",
    )
    monthly = [count(months[k], k) if months[k] is not None else None for k in keys]
    check(not any(monthly[int(through[5:7]) :]), "Usage appears after the cutoff month")
    check(
        sum(n or 0 for n in monthly) == total,
        "Monthly counts do not add up to the token total",
    )

    channels = raw.get("channels")
    check(isinstance(channels, dict), "channels must map tool names to usage data")
    tools, credits = [], []
    for name, stats in channels.items():
        name = text(name, "Tool name", 100)
        check(isinstance(stats, dict), "Tool usage must be a JSON object")
        tokens = count(stats.get("tokens"), "channels.tokens")
        amount = number(stats.get("credits", 0), "channels.credits")
        if tokens:
            events = stats.get("nonzero_events")
            if events is not None:
                events = count(events, "channels.nonzero_events")
            tools.append({"name": name, "tokens": tokens, "events": events})
        if amount:
            credits.append({"name": name, "amount": amount})
    check(
        sum(t["tokens"] for t in tools) == total,
        "Tool counts do not add up to the token total",
    )

    days = raw.get("days")
    if days is not None:
        check(
            isinstance(days, dict),
            "days must map YYYY-MM-DD dates to positive integers",
        )
        by_month = Counter()
        for day, tokens in days.items():
            check(
                iso_day(day, year, "days") <= through,
                "days contains a date after the report cutoff",
            )
            check(
                count(tokens, "days") > 0,
                "days must contain only dates with positive counts",
            )
            by_month[day[:7]] += int(tokens)
        check(
            all(by_month[k] == (months[k] or 0) for k in keys),
            "Daily counts do not match the monthly totals",
        )
        days = {k: int(days[k]) for k in sorted(days)}
    hours = raw.get("hours")
    if hours is not None:
        check(
            isinstance(hours, list) and len(hours) == 24,
            "hours must be an array of 24 hourly token totals",
        )
        hours = [count(n, "hours") for n in hours]
        check(sum(hours) == total, "Hourly counts do not add up to the token total")

    # Project only the fields the report uses. Never embed the entire source aggregate.
    return {
        "year": year,
        "through": through,
        "total": total,
        "cache": cache,
        "months": monthly,
        "days": days,
        "hours": hours,
        "tools": sorted(tools, key=lambda t: -t["tokens"]),
        "credits": credits,
        "machine": text(raw.get("machine", "Local machine"), "machine", 100),
    }


def scenarios(path, credits, lang="en"):
    if not path:
        return []
    check(
        len(credits) == 1,
        "Estimates require one tool with credits. Credits from different tools cannot be combined.",
    )
    raw = load(path)
    check(isinstance(raw, list), "scenarios must be a JSON array")
    amount = credits[0]["amount"]
    estimates = []
    for item in raw:
        check(isinstance(item, dict), "Each estimate scenario must be a JSON object")
        name = text(item.get("name"), "Scenario name", 100)
        source = item.get("source", "")
        check(isinstance(source, str), "Scenario source must be an HTTPS URL")
        if source:
            url = urlsplit(source)
            check(
                source.startswith("https://")
                and url.hostname
                and url.username is None
                and not re.search(r"[\s\\\x00-\x1f]", source),
                "Scenario source must be an HTTPS URL without credentials",
            )
        if "tokens_per_credit" in item:
            n = amount * number(item["tokens_per_credit"], "tokens_per_credit")
            method = (
                "Estimate from a historical ratio. Actual usage is unverified."
                if lang == "en"
                else "历史比例推估（未核实为本机实际用量）"
            )
        else:
            weights, prices = item.get("weights"), item.get("prices_per_million")
            check(
                isinstance(weights, dict)
                and isinstance(prices, dict)
                and weights.keys() == prices.keys(),
                "Prices and weights must use the same categories",
            )
            weight = sum(number(v, "weights") for v in weights.values())
            check(
                math.isclose(weight, 1, abs_tol=1e-7), "Scenario weights must sum to 1"
            )
            price = sum(
                weights[k] * number(v, "prices_per_million") for k, v in prices.items()
            )
            check(price > 0, "Weighted price must be positive")
            n = (
                amount
                * number(item.get("usd_per_credit"), "usd_per_credit")
                / price
                * 1e6
            )
            method = (
                f"Estimated buying power at ${price:.6g} per million tokens. Actual usage may differ."
                if lang == "en"
                else f"价格等值 · ${price:.6g}/百万 tokens（非实际消耗）"
            )
        estimates.append(
            {
                "name": name,
                "tokens": number(n, "Estimated token count"),
                "source": source,
                "method": method,
            }
        )
    return estimates


def report_data(
    audit,
    *,
    title=DEFAULT_TITLE,
    story=None,
    comparison=None,
    estimates=None,
    share=False,
    lang="en",
    web_demo=False,
):
    check(lang in LANGUAGES, "Choose en or zh for the report language")
    raw = load(audit)
    data = validate(raw)
    data.update(
        demo=raw.get("is_demo") is True,
        webDemo=web_demo,
        lang=lang,
        share=share,
        story={},
        title=DEFAULT_TITLE,
        comparison=None,
        scenarios=[],
    )
    check(
        not web_demo or (data["demo"] and not share),
        "--web-demo requires an is_demo=true fixture and cannot be used with --share",
    )
    if share:
        # No need to even open private sidecar files for a shareable report.
        data.update(machine=None, days=None, hours=None, credits=[])
        # A custom channel label can itself be a private account or project name.
        grouped = Counter()
        other_label = "Other tools" if lang == "en" else "其他工具"
        for tool in data["tools"]:
            name = tool["name"] if tool["name"] in KNOWN_TOOLS else other_label
            grouped[name] += tool["tokens"]
        data["tools"] = [{"name": k, "tokens": n} for k, n in grouped.most_common()]
        return data
    diagnostics = raw.get("diagnostics", {})
    data["warnings"] = [
        f"{label} {diagnostics[key]:,}"
        for key, label in COVERAGE_FIELDS[lang].items()
        if isinstance(diagnostics, dict)
        and type(diagnostics.get(key)) is int
        and diagnostics[key] > 0
    ]
    data["title"] = title[:100]
    data["story"] = read_story(story, data["year"], data["through"], lang)
    data["scenarios"] = scenarios(estimates, data["credits"], lang)
    if comparison:
        other = validate(load(comparison))
        data["comparison"] = {
            "label": other["machine"],
            "total": other["total"],
            "through": other["through"],
        }
    return data


def demo_metadata(lang):
    """Only fixed strings belong in the public card, never personal story data."""
    base = "https://pccoding666.github.io/ai-token-wrapped/"
    if lang == "zh":
        url = base + "zh.html"
        title = "AI Token Wrapped · 你的年度 AI 唱片"
        description = "让 AI 把每个月的用量谱成旋律，把一起做过的事写进唱片内页。打开虚构样例，听听这一年。"
        alt = "AI Token Wrapped 的山间日落唱片封面"
    else:
        url = base
        title = "AI Token Wrapped · Your year with AI, on vinyl"
        description = "Your token history shapes the music. Your agent writes the liner notes from memories you choose. Play the demo."
        alt = "AI Token Wrapped record sleeve with a mountain sunset"
    return f"""<meta name="description" content="{description}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{base}">
<link rel="alternate" hreflang="zh-CN" href="{base}zh.html">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="{base}social.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{base}social.png">
<meta name="twitter:image:alt" content="{alt}">"""


def render(data):
    # Escape HTML raw-text terminators even inside a non-executable JSON script.
    escapes = {ord(c): f"\\u{ord(c):04x}" for c in "<>&\u2028\u2029"}
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).translate(escapes)
    template = (ASSETS / "wrapped.html").read_text(encoding="utf-8")
    locale = (ASSETS / "locale.js").read_text(encoding="utf-8")
    if data.get("webDemo"):
        locale += "\n" + (ASSETS / "demo.js").read_text(encoding="utf-8")
    parts = {
        "/*__CSS__*/": (ASSETS / "wrapped.css").read_text(encoding="utf-8"),
        "/*__ART__*/": (ASSETS / "art.js").read_text(encoding="utf-8"),
        "/*__SCORE__*/": (ASSETS / "score.js").read_text(encoding="utf-8"),
        "/*__MOTION__*/": (ASSETS / "motion.js").read_text(encoding="utf-8"),
        "/*__LOCALE__*/": locale,
        "__LANG__": "zh-CN" if data.get("lang") == "zh" else "en",
        "__META__": demo_metadata(data["lang"]) if data.get("webDemo") else "",
        "/*__JS__*/": (ASSETS / "wrapped.js").read_text(encoding="utf-8"),
        "__DATA__": encoded,
    }
    for marker in parts:
        check(
            template.count(marker) == 1, f"Template must contain exactly one {marker}"
        )
    # Never reinterpret placeholders or regex backreferences inside inserted content.
    return re.sub("|".join(map(re.escape, parts)), lambda m: parts[m[0]], template)


def save_report(path, document):
    # Keep private output owner-only on POSIX. Replace only after a full write.
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    pending = Path(temp.name)
    try:
        with temp:
            temp.write(document)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path, help="token-audit/v1 aggregate JSON")
    add_language_option(parser)
    parser.add_argument(
        "--web-demo",
        action="store_true",
        help="Include social preview metadata for the public synthetic demo only",
    )
    parser.add_argument("--out", type=Path, required=True, help="output HTML")
    parser.add_argument("--comparison", type=Path, help="independent machine aggregate")
    parser.add_argument(
        "--scenarios", type=Path, help="optional credit assumptions JSON"
    )
    parser.add_argument("--title", default=DEFAULT_TITLE)
    parser.add_argument("--story", type=Path, help="reviewed personal story JSON")
    parser.add_argument(
        "--share",
        action="store_true",
        help="omit personal details, events, daily/hourly data and estimates",
    )
    args = parser.parse_args()
    try:
        inputs = (args.audit, args.story, args.comparison, args.scenarios)
        check(
            all(args.out.resolve() != p.resolve() for p in inputs if p),
            "Output cannot overwrite an input file",
        )
        data = report_data(
            args.audit,
            title=args.title,
            story=args.story,
            comparison=args.comparison,
            estimates=args.scenarios,
            share=args.share,
            lang=args.lang,
            web_demo=args.web_demo,
        )
        save_report(args.out, render(data))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    edition = (
        "public demo"
        if args.web_demo
        else "shareable report"
        if args.share
        else "private report"
    )
    print(f"Wrote {edition}:", args.out)


if __name__ == "__main__":
    main()
