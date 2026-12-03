---
item: 7.266.00
test: voc-datalake/lambda/stream/src/assistant/runtime/default-window.test.ts::the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own (14 days)
digest: 3124372fd4f762a726cff9f03f574394cc8aebe646f17b65e44fd3dbc9e1e9bd
verdict: ACCEPT
evaluator: voc-eval/179
author: voc-mp-e/author
sha: 76faa0fd0
tree: 48c364a65e7e3503f3c95bf0ba1ad89b260e0c22
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A request that names no analysis window gets one default, 14 days (the browser's own): the system prompt describes the window the tools read, and search_feedback is sent it.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/default-window.test.ts -t '^the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own \(14 days\)$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 76faa0fd0, the carry's base.

## Break

The prompt describes its own 7 days.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/runtime/system-prompt.ts b/voc-datalake/lambda/stream/src/assistant/runtime/system-prompt.ts
--- a/voc-datalake/lambda/stream/src/assistant/runtime/system-prompt.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/system-prompt.ts
@@ -128,7 +128,7 @@
 
 /** Request-specific block, placed after the cache checkpoint. */
 export function buildDynamicPrompt({ page, props, isAdmin, now, projectPreload, categoryRestricted, aiWriting }: DynamicPromptInput): string {
-  const days = props.days ?? DEFAULT_WINDOW_DAYS;
+  const days = props.days ?? 7;
   const windowText = days === ALL_TIME_DAYS ? 'all time' : `the last ${days} days`;
   const basis = props.dateBasis === 'review' ? 'review date (when the customer wrote it)' : 'import date';
   const language = isSupportedLanguage(props.responseLanguage) ? props.responseLanguage : undefined;
```

## Red

```
     × is the same number in the prompt and in a tool’s query, and the browser’s own (14 days) 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/assistant/runtime/default-window.test.ts > the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own (14 days)
AssertionError: expected { prompt: 7, tools: 14 } to strictly equal { prompt: 14, tools: 14 }
- Expected
+ Received
-   "prompt": 14,
+   "prompt": 7,
 ❯ src/assistant/runtime/default-window.test.ts:25:55
```

The failure is the test's own expectation, shown above.

## Green

After `system-prompt.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own (14 days) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own (14 days) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the same number in the prompt and in a tool’s query, and the browser’s own (14 days) 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Is the same number in the prompt and in a tool’s query, and the browser’s own (14 days).
- **Real path.** The real system prompt builder, the tools' window query and the search_feedback tool, over the tool fixtures' fake service calls (the search's engine call records the window it is sent); nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the prompt describes its own 7 days), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
