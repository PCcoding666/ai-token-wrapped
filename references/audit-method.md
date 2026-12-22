# Local usage audit reference

## Known source map

The first nine rows cover ten built-in tools. The last three rows document gaps and possible overlaps. The scanner reads known paths under the selected home directory, including JSONL files that can contain conversation content. It retains usage fields and aggregate metadata in the result. Keep that JSON local because it includes the machine label, model labels and temporal activity patterns. Do not infer consent to mine conversation text from a request for usage statistics.

| Tool | Local source | Grain / reconciliation |
|---|---|---|
| Codex Desktop / CLI | `~/.codex/sessions/**/*.jsonl`, `archived_sessions/**/*.jsonl` | event_msg / payload.type=token_count / info.last_token_usage. State SQLite used for rollout path/model labels only. Exact event fingerprint timestamp + cumulative and request usage. Exclude fork-copy records sharing session_meta timestamp; exclude unchanged cumulative event. Inspect fork schemas that use different history copy conventions. |
| Claude Code | `~/.claude/projects/**/*.jsonl` | assistant message ID; max complete input/output/cache usage; distinct assistant content block events can repeat same usage. |
| Qoder | `~/.qoder/projects/**/*.jsonl` | assistant usage; request anchor or message ID, input/output/cache/credits. Old clients often have credits but zero token counters. Inspect `~/.qoder/logs/sessions` numeric response metadata if it actually contains token counters. Reconcile project vs response logs by request identity before adding. |
| Pi | `~/.pi/agent/sessions/**/*.jsonl` | assistant responseId or timestamp/event ID; explicit totalTokens includes cache fields; reasoning is output subset. |
| Antigravity IDE, CLI, Orca | `~/.gemini/antigravity{,-cli}/brain/**/*.jsonl`; macOS `~/Library/Application Support/Orca/agy-sessions/**/*.jsonl` | PLANNER_RESPONSE, timestamp/step/model/count tuple; chunk/full exports repeat. Verify whether schema has separate noncache input and cache_read; when cache_read > input, cannot treat it as subset of input. |
| Hermes | `~/.hermes/state.db`, sessions table | started_at + per-session cumulative counts; not precise cross-month attribution. Cache/uncached interpretation should be checked per provider. |
| OpenCode | `~/.local/share/opencode/opencode.db`, message table | assistant message JSON tokens; output reasoning may be a subset. Prefer explicit total. |
| WorkBuddy / CodeBuddy | `~/.workbuddy-ai/projects/**/*.jsonl`, `~/.codebuddy/projects/**/*.jsonl` | providerData.rawUsage, unique trace ID or conversationRequestId/messageId/stepSeq, same response repeated across function blocks. |
| Grok | `~/.grok/sessions/**/*.jsonl` | params.update.usage cumulative per session; accumulate nonnegative delta, detect resets. |
| CC Switch | `~/.cc-switch/cc-switch.db` | proxy_request_logs.data_source and usage_daily_rollups; imported session and proxy records may duplicate harness. Compare overlap before counting any extra. Excluded by default. |
| OpenClaw / Clawdbot | local agent SQLite transcript tables | session entry snapshot totals are not necessarily lifetime totals; alias/migration copies may repeat. Only add independently validated request usage, never current context counters. |
| Cursor | local ai-tracking / chat SQL stores | code tracking counters and conversation metadata are not token accounting. Check authorized provider-native usage exports rather than estimating from message text. |

Only inspect paths scoped to the actual task and machine. Reconcile ambiguous caches and recorded raw usage, mark unreliable rows, and don't search for or print secrets. Verify new adapters against sample *numeric fields* and synthetic duplicate/zero/fork cases. If an unsupported schema appears, report it instead of manufacturing a value. A path existing is not evidence that the metric is populated.

### Date and granularity

The default timezone is `local`. The host system applies the UTC offset for each event, including daylight saving transitions. For repeatable cross-machine runs, set `--timezone` to an installed IANA name such as `Asia/Singapore`. Timestamps without an offset are interpreted as wall time in the selected zone. The report runs from January 1 to the inclusive `--through` date. Without an explicit cutoff, it uses today or December 31 of a past year. If only a cutoff is supplied, its year is used.

The `token-audit/v1` aggregate keeps the existing monthly and tool fields. It adds two optional fields for private storytelling.

| Field | Interpretation |
|---|---|
| `months` | Twelve `YYYY-MM` keys. A null means no positive count was observed. Months after the cutoff are null. |
| `days` | `YYYY-MM-DD` keys with positive token totals only. Empty for no observations. A missing day can reflect absent logs. |
| `hours` | 24 token totals by local clock hour, indexed 0 through 23. Repeated hours during a fall DST change share a bin. These bins measure token volume and cannot establish hours worked. |
| `channels` | Tool totals and monthly breakdowns. Credits and zero-token telemetry stay separate from positive events. Model labels from threads are provisional. |

Each of the month, day, hour and tool sums must match `total_tokens`. Older aggregates can lack `days` or `hours`. Omit the corresponding insights when those fields are missing. Never distribute monthly totals over guessed dates. Hermes reports entire sessions at their start time, so dates and peak hours may skew. Grok uses differences between cumulative readings, including a preceding reading outside the requested year when available.

Check `diagnostics` before describing coverage. Invalid timestamps and unreadable rows are skipped. If an event reports cache reads exceeding its explicit total, the total is retained and the inconsistent cache contribution is excluded (`cache_read_exceeds_total`). Some diagnostics describe all files inspected, including records outside the selected year.

### Fork detection

Copied historical entries often share the exact timestamp of new session_meta; real subsequent events can start at a huge inherited cumulative value. Exclude copied prefix only if there is evidence from the schema (fork/parent metadata and matching copied timestamp). Same cumulative repeated within a thread is usually repeated telemetry, not a separate request. Preserve per-request last_token_usage, not sum of cumulative balances. Cross-file duplicate fingerprint is conservative, and other fork-history implementations may require different detection. Missing original rollouts do not authorize substituting cumulative DB totals. Check samples and explain residual uncertainty.

## Credits and price scenarios

- Budget equivalent: credits × verified subscription or add-on USD/credit. Not necessarily actual paid spend; promotions/enterprise allowances affect price.
- Cost-weighted average per million = Σ(token proportion × price per million by category). Fractions describe **total token composition**, not cache-hit rate among inputs. Separate cache read/write, miss, output; prices and weights must use matching categories. Token buying power = budget / weighted per-million price × 1,000,000. If specific model prices cannot be checked, do not invent.
- Actual-volume proxy: independent same-tool historical total tokens / credits; compare tasks, cache, model mix, and period. Label as estimate; don't mix with purchasing-power estimate.
- Quote exact source URLs, date, currency and assumption near each scenario. Recheck pricing at each run; current API prices may differ from historical rates.

The renderer accepts a JSON array of these structures (illustrative synthetic numbers, not actual prices):

```json
[
  {
    "name": "Illustrative price equivalent",
    "source": "https://example.com/official-pricing",
    "usd_per_credit": 0.01,
    "weights": {"cache_read": 0.90, "input": 0.08, "output": 0.02},
    "prices_per_million": {"cache_read": 0.10, "input": 1.0, "output": 4.0}
  },
  {
    "name": "Historical same-tool proxy",
    "tokens_per_credit": 10000,
    "source": "https://example.com/independent-usage-evidence"
  }
]
```

Replace synthetic numbers and source with verified current evidence before use. Include a cache_write category when data supports it. A cheap-model estimate is a buying-power comparison, not a measured usage number. Do not combine credits across tools whose credits use different currencies or quantities; only use scenario helper when a single credits unit is verified.

## Verification and output

Run `python3 tests/test_audit.py` before relying on modified adapters. Check actual machine results for sensible cache and output proportions and large discrepancies. Compare independently observable usage summaries if available. Deliver aggregate JSON and a private HTML only on request. If comparison data was supplied by the user rather than independently read, label explicitly in the comparison machine name or report. Never include raw logs in HTML or external/public destinations unless specifically authorized.
