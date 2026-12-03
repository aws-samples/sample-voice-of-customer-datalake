---
item: 7.266.00
test: voc-datalake/lambda/stream/src/assistant/runtime/default-window.test.ts::the default analysis window > is the window search_feedback reads when the page sends none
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
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/runtime/default-window.test.ts -t '^the default analysis window > is the window search_feedback reads when the page sends none$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 76faa0fd0, the carry's base.

## Break

search_feedback is sent no window when the page names none.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/server/core.ts b/voc-datalake/lambda/stream/src/assistant/tools/server/core.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/server/core.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/server/core.ts
@@ -126,7 +126,7 @@
     const labels = await readCategoryLabeller(deps, ctx);
     const result = await deps.searchFeedback(isRecord(input) ? input : {}, {
       scope,
-      days: ctx.props.days ?? DEFAULT_WINDOW_DAYS,
+      days: ctx.props.days,
       dateBasis: ctx.props.dateBasis,
       categoryLabel: (id) => labels.category(id),
       ...flooredSearch(ctx),
```

## Red

```
     × is the window search_feedback reads when the page sends none 12ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/assistant/runtime/default-window.test.ts > the default analysis window > is the window search_feedback reads when the page sends none
AssertionError: expected [ undefined ] to strictly equal [ 14 ]
- Expected
+ Received
-   14,
+   undefined,
 ❯ src/assistant/runtime/default-window.test.ts:34:18
```

The failure is the test's own expectation, shown above.

## Green

After `core.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the window search_feedback reads when the page sends none 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the window search_feedback reads when the page sends none 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/assistant/runtime/default-window.test.ts > the default analysis window > is the window search_feedback reads when the page sends none 8ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Is the window search_feedback reads when the page sends none.
- **Real path.** The real system prompt builder, the tools' window query and the search_feedback tool, over the tool fixtures' fake service calls (the search's engine call records the window it is sent); nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (search_feedback is sent no window when the page names none), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
