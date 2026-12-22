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
COVERAGE_FIELDS = {
    "codex_missing_rollouts": "Codex 索引中找不到的日志文件",
    "invalid_json_rows": "无法解析的日志行",
    "read_errors": "读取失败的文件",
    "directory_read_errors": "读取失败的目录",
    "invalid_timestamps": "无法解析的时间",
    "cache_read_exceeds_total": "缓存读数异常且已剔除该读数的记录",
    "codex_delta_mismatch": "Codex 增量与单次用量不一致的记录",
}


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"{path.name} 第 {exc.lineno} 行第 {exc.colno} 列 JSON 格式有误"
        ) from exc


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(value, field):
    check(
        type(value) in (int, float) and 0 <= value <= 2**53 - 1,
        f"{field} 需要非负数，且不能超出浏览器的精确数值范围",
    )
    return value


def count(value, field):
    value = number(value, field)
    check(int(value) == value, f"{field} 需要整数")
    return int(value)


def text(value, field, limit):
    check(isinstance(value, str) and value.strip(), f"{field} 需要非空文本")
    value = value.strip()
    check(len(value) <= limit, f"{field} 最多 {limit} 个字符")
    return value


def iso_day(value, year, field):
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} 需要有效的 YYYY-MM-DD 日期") from None
    check(
        day.isoformat() == value and day.year == year,
        f"{field} 必须在报告年份内且格式为 YYYY-MM-DD",
    )
    return value


def read_story(path, year, through):
    if not path:
        return {}
    raw = load(path)
    limits = {"name": 32, "title": 40, "intro": 160, "letter": 600}
    check(
        isinstance(raw, dict) and set(raw) <= {*limits, "memories"},
        "story 只允许 name、title、intro、letter 和 memories",
    )
    result = {k: text(raw[k], k, limit) for k, limit in limits.items() if k in raw}
    if "memories" in raw:
        memories = raw["memories"]
        check(
            isinstance(memories, list) and len(memories) <= 12,
            "memories 应为最多 12 条回忆的数组",
        )
        clean = []
        for i, item in enumerate(memories, 1):
            field = f"第 {i} 条回忆"
            check(
                isinstance(item, dict) and set(item) == {"date", "title", "body"},
                f"{field} 需要且仅允许 date、title、body",
            )
            when = text(item["date"], f"{field} date", 10)
            start = iso_day(when + "-01" if len(when) == 7 else when, year, field)
            check(start <= through, f"{field} 晚于报告截止日")
            clean.append(
                {
                    "date": when,
                    "title": text(item["title"], f"{field} title", 48),
                    "body": text(item["body"], f"{field} body", 260),
                }
            )
        result["memories"] = sorted(clean, key=lambda item: item["date"])
    return result


def validate(raw):
    check(
        isinstance(raw, dict) and raw.get("schema") == "token-audit/v1",
        "需要 token-audit/v1 汇总 JSON，请勿传入原始日志",
    )
    year = count(raw.get("year"), "year")
    through = iso_day(raw.get("through"), year, "through")
    total = count(raw.get("total_tokens"), "total_tokens")
    cache = count(raw.get("cache_read_tokens"), "cache_read_tokens")
    check(cache <= total, "缓存读取量超过总量，请核对字段口径")

    keys = [f"{year:04d}-{i:02d}" for i in range(1, 13)]
    months = raw.get("months")
    check(
        isinstance(months, dict) and set(months) == set(keys),
        "months 需要全年 12 个 YYYY-MM 键，缺失用 null",
    )
    monthly = [count(months[k], k) if months[k] is not None else None for k in keys]
    check(not any(monthly[int(through[5:7]) :]), "截止月之后仍有用量")
    check(sum(n or 0 for n in monthly) == total, "各月之和与总量不符")

    channels = raw.get("channels")
    check(isinstance(channels, dict), "channels 需要工具名称到统计数据的映射")
    tools, credits = [], []
    for name, stats in channels.items():
        name = text(name, "工具名称", 100)
        check(isinstance(stats, dict), "工具统计数据需要 JSON 对象")
        tokens = count(stats.get("tokens"), "channels.tokens")
        amount = number(stats.get("credits", 0), "channels.credits")
        if tokens:
            events = stats.get("nonzero_events")
            if events is not None:
                events = count(events, "channels.nonzero_events")
            tools.append({"name": name, "tokens": tokens, "events": events})
        if amount:
            credits.append({"name": name, "amount": amount})
    check(sum(t["tokens"] for t in tools) == total, "各工具之和与总量不符")

    days = raw.get("days")
    if days is not None:
        check(isinstance(days, dict), "days 需要 YYYY-MM-DD 到正整数的映射")
        by_month = Counter()
        for day, tokens in days.items():
            check(iso_day(day, year, "days") <= through, "days 晚于报告截止日")
            check(count(tokens, "days") > 0, "days 只收录有用量的日期")
            by_month[day[:7]] += int(tokens)
        check(
            all(by_month[k] == (months[k] or 0) for k in keys), "逐日用量与月度汇总不符"
        )
        days = {k: int(days[k]) for k in sorted(days)}
    hours = raw.get("hours")
    if hours is not None:
        check(
            isinstance(hours, list) and len(hours) == 24,
            "hours 需要 24 个小时的用量数组",
        )
        hours = [count(n, "hours") for n in hours]
        check(sum(hours) == total, "各小时之和与总量不符")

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


def scenarios(path, credits):
    if not path:
        return []
    check(
        len(credits) == 1,
        "估算需要且仅支持一个有 credits 的工具，不同工具的额度不可相加",
    )
    raw = load(path)
    check(isinstance(raw, list), "scenarios 需要 JSON 数组")
    amount = credits[0]["amount"]
    estimates = []
    for item in raw:
        check(isinstance(item, dict), "每种估算情景应为 JSON 对象")
        name = text(item.get("name"), "情景名称", 100)
        source = item.get("source", "")
        check(isinstance(source, str), "情景来源应为 HTTPS URL")
        if source:
            url = urlsplit(source)
            check(
                source.startswith("https://")
                and url.hostname
                and url.username is None
                and not re.search(r"[\s\\\x00-\x1f]", source),
                "情景来源需要不含凭据的 HTTPS URL",
            )
        if "tokens_per_credit" in item:
            n = amount * number(item["tokens_per_credit"], "tokens_per_credit")
            method = "历史比例推估（未核实为本机实际用量）"
        else:
            weights, prices = item.get("weights"), item.get("prices_per_million")
            check(
                isinstance(weights, dict)
                and isinstance(prices, dict)
                and weights.keys() == prices.keys(),
                "价格与权重需要相同的类别",
            )
            weight = sum(number(v, "weights") for v in weights.values())
            check(math.isclose(weight, 1, abs_tol=1e-7), "情景权重之和应为 1")
            price = sum(
                weights[k] * number(v, "prices_per_million") for k, v in prices.items()
            )
            check(price > 0, "加权价格应大于 0")
            n = (
                amount
                * number(item.get("usd_per_credit"), "usd_per_credit")
                / price
                * 1e6
            )
            method = f"价格等值 · ${price:.6g}/百万 tokens（非实际消耗）"
        estimates.append(
            {
                "name": name,
                "tokens": number(n, "估算数量"),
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
):
    raw = load(audit)
    data = validate(raw)
    data.update(
        demo=raw.get("is_demo") is True,
        share=share,
        story={},
        title=DEFAULT_TITLE,
        comparison=None,
        scenarios=[],
    )
    if share:
        # No need to even open private sidecar files for a shareable report.
        data.update(machine=None, days=None, hours=None, credits=[])
        # A custom channel label can itself be a private account or project name.
        grouped = Counter()
        for tool in data["tools"]:
            name = tool["name"] if tool["name"] in KNOWN_TOOLS else "其他工具"
            grouped[name] += tool["tokens"]
        data["tools"] = [{"name": k, "tokens": n} for k, n in grouped.most_common()]
        return data
    diagnostics = raw.get("diagnostics", {})
    data["warnings"] = [
        f"{label} {diagnostics[key]:,}"
        for key, label in COVERAGE_FIELDS.items()
        if isinstance(diagnostics, dict)
        and type(diagnostics.get(key)) is int
        and diagnostics[key] > 0
    ]
    data["title"] = title[:100]
    data["story"] = read_story(story, data["year"], data["through"])
    data["scenarios"] = scenarios(estimates, data["credits"])
    if comparison:
        other = validate(load(comparison))
        data["comparison"] = {
            "label": other["machine"],
            "total": other["total"],
            "through": other["through"],
        }
    return data


def render(data):
    # Escape HTML raw-text terminators even inside a non-executable JSON script.
    escapes = {ord(c): f"\\u{ord(c):04x}" for c in "<>&\u2028\u2029"}
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).translate(escapes)
    template = (ASSETS / "wrapped.html").read_text(encoding="utf-8")
    parts = {
        "/*__CSS__*/": (ASSETS / "wrapped.css").read_text(encoding="utf-8"),
        "/*__ART__*/": (ASSETS / "art.js").read_text(encoding="utf-8"),
        "/*__SCORE__*/": (ASSETS / "score.js").read_text(encoding="utf-8"),
        "/*__MOTION__*/": (ASSETS / "motion.js").read_text(encoding="utf-8"),
        "/*__JS__*/": (ASSETS / "wrapped.js").read_text(encoding="utf-8"),
        "__DATA__": encoded,
    }
    for marker in parts:
        check(template.count(marker) == 1, f"模板中需要且仅允许一个 {marker}")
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
            "输出路径不能覆盖输入文件",
        )
        data = report_data(
            args.audit,
            title=args.title,
            story=args.story,
            comparison=args.comparison,
            estimates=args.scenarios,
            share=args.share,
        )
        save_report(args.out, render(data))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(
        "Wrote shareable report:" if args.share else "Wrote private report:", args.out
    )


if __name__ == "__main__":
    main()
