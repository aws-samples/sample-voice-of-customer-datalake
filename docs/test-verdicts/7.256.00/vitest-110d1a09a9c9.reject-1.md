---
item: 7.256.00
test: voc-datalake/lambda/stream/src/evals/rubric-rules.test.ts::numbers_say_their_window > keeps a window a tool call read, by its days or by its default (30 with none)
digest: d79c18f83ea5804699d8cf20ef3ed9669f0d28f0bab5d2238abbad9a1b80be87
verdict: REJECT
evaluator: voc-eval/186
author: voc-mp-c/author
sha: e6235f5dd
tree: 65790339ccac6013362cda212d5a1e0cef3a1032
checks:
  tests_item: false
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-rules.test.ts -t '^numbers_say_their_window > keeps a window a tool call read, by its days or by its default \(30 with none\)$'
```

## Reasons

1. **The title says the opposite of what the test pins.** It names the tools' default as 30, but since 7.266.00 (one
   default analysis window) the tools' default is the stream's `DEFAULT_WINDOW_DAYS`, 14. Since 7.270.00 the test
   asserts that: `metrics({ metric: 'summary' })` with `the last ${DEFAULT_WINDOW_DAYS} days`. A reader of the registry, the CHANGELOG or a verdict is told the rule keeps 30 days with no
   window, which is wrong. The code and the assertions are right, and the test still fails on its break (re-recorded
   and accepted at 7.270.00); only its name misstates what it guards. So tests_item is false.
2. **Why a REJECT and not a replace:** `register --replace` refuses a test that was ever accepted, so a wrong title
   leaves the registry only through a reviewed `retire` record of a rejected test (docs/feature-tests/README.md). This
   rejection is that path's first step, at voc-lead's and voc-mp-e's request. The author's root (voc-mp-c) retitles the
   test, or voc-mp-e with its new title registered beside it, and proposes the retire. I review the retire and
   accept the new title on its break.
   **Fix:** retitle it to "numbers_say_their_window > keeps a window a tool call read, by its days or by its default (DEFAULT_WINDOW_DAYS with none)". Drop the comment above it that calls the retitle the evaluator's: an
   evaluator edits no test.

No break was needed for this verdict: what it rejects is the title, read against the test's own assertions on the
staged tree.
