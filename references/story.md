# Writing the sleeve notes

Write like someone who was there and paid attention. The most valuable line often recalls a choice the user made, such as removing a feature, keeping a rough version, or asking a collaborator to try it. Look for a moment that could not belong to any other person.

## Inputs

The renderer accepts a UTF-8 JSON object. Every top-level field is optional. Omit unknowns and empty strings. Only these keys are accepted.

| Field | Limit | Use |
| --- | --- | --- |
| `name` | 32 characters | Chosen display name, never an inferred account ID |
| `title` | 40 | Short album title. Aim for two balanced lines separated by `\n`, about 3–5 Chinese characters each. The design adds an orange dot. |
| `intro` | 160 | One or two sentences with a specific object or outcome |
| `memories` | 12 entries | Usually 3–6 different turning points in the year |
| `letter` | 600 | A short closing note. Use `\n\n` between paragraphs. |

Each memory requires exactly `date` (local `YYYY-MM` or `YYYY-MM-DD`), `title` (up to 48 characters) and `body` (up to 260). Keep most bodies under 100 Chinese characters. Dates must fall within the selected period. The renderer sorts entries and looks up the **whole** day's or month's usage automatically. A missing numeric value does not invalidate an independently documented event.

## Working from evidence

1. Find the first and last recorded month, highest day and most-used tools. Use only the user's authorized project notes or agent memories to find nearby events. A timestamp on a summary can be later than the work. Reduce precision when needed. If no date is supported, use the detail only in undated text when the year is known.
2. For each candidate, privately check the source, what was tried, what the user decided and what actually happened. Keep a plan as a plan. An unfinished experiment, a surprising failure and a changed mind can all belong here. Do not infer a late-night work habit from background traffic.
3. Connect a few moments through one recurring question or object. Show a change with two details. Avoid generic praise, personality labels and invented dialogue. Paraphrase the evidence. Strip client names, private third-party details, secrets, sensitive topics, repository paths, links and raw conversation content.
4. Read the letter against the opening. If swapping the name still makes it fit anyone, replace a vague sentence with an observed detail. If evidence is sparse, shorten or omit the story. Never ask the user to fill JSON.

Example based on fictional notes about a stargazing app. The full [demo story](../examples/demo.story.json) shows how one image returns in the letter.

```json
{
  "title": "把星空\n装进口袋",
  "memories": [
    {
      "date": "2026-04",
      "title": "爸爸没找到放大键",
      "body": "你把第一版拿给爸爸试。他一直用两根手指去捏屏幕。那天我们删了角落里那两个小小的加减号，把双指缩放接了进去。"
    }
  ]
}
```

If a memory is missing, a useful optional question is “今年和 AI 一起做过的事里，有没有一个你一直记得的小细节？” A data-only edition remains usable without an answer.
