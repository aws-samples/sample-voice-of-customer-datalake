---
item: 7.273.00
test: voc-datalake/lambda/stream/src/assistant/tools/server/plan-slips.test.ts::the catalogue and plan guidance slips of 7.269.00 > (4) titles each import for its kind of source, an app connector’s too
digest: ad69bbdce9a8ac249c8bbbf27ce3244f0b95440131a92ffd03b75888a97e25c8
verdict: ACCEPT
evaluator: voc-eval/191
author: voc-mp-c/author
sha: da712ce10
tree: bfe5df6dcd81114f8175da00e486367d91dc5cb4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The system prompt tells the model to say a read the service failed, quoting it, even when the work goes on; the plan catalogue writes each write's step with its pack and kind, lists no card-only write and shows one complete import with its source_run wait; the guidance titles each import for its kind of source and writes the routing lookups as plan_lookup calls; the eval runner reads an approved plan's answer the same way whether a case lists it or not.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/assistant/tools/server/plan-slips.test.ts -t '^the catalogue and plan guidance slips of 7\.269\.00 > \(4\) titles each import for its kind of source, an app connector’s too$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at da712ce10, the carry's base.

## Break

The guidance titles every import "Import every configured review page", an app's too.

```diff
diff --git a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
--- a/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
+++ b/voc-datalake/lambda/stream/src/assistant/tools/guidance.ts
@@ -70,8 +70,7 @@
     + 'a project with personas, a PR/FAQ and a prototype for it"): a create_app_connector step for each app or review page, '
     + 'producing source_platform; then for each kind of source (app_reviews_ios, app_reviews_android, web_reviews) ONE '
     + 'run_source {source: <kind>} after all its connectors, which imports every configured app or page of that kind: '
-    + 'title it for its kind (app_reviews_ios "Import every configured App Store app", app_reviews_android "Import every '
-    + 'configured Google Play app", web_reviews "Import every configured review page") and say so, then a source_run wait '
+    + 'title it so (e.g. "Import every configured review page") and say so, then a source_run wait '
     + 'on its execution_id; '
     + 'then ONE insights think step after every wait, with choose_from: '
     + `the candidate issues you write out (${PLAN_FIELD_LIMITS.candidatesMin}-${PLAN_FIELD_LIMITS.candidatesMax}, each a `
```

## Red

```
     × (4) titles each import for its kind of source, an app connector’s too 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (4) titles each import for its kind of source, an app connector’s too
AssertionError: expected [ false, false, true ] to strictly equal [ true, true, true ]
- Expected
+ Received
-   true,
-   true,
+   false,
+   false,
 ❯ src/assistant/tools/server/plan-slips.test.ts:54:46
```

The failure is the test's own expectation, shown above.

## Green

After `guidance.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (4) titles each import for its kind of source, an app connector’s too 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (4) titles each import for its kind of source, an app connector’s too 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/assistant/tools/server/plan-slips.test.ts > the catalogue and plan guidance slips of 7.269.00 > (4) titles each import for its kind of source, an app connector’s too 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** (4) titles each import for its kind of source, an app connector’s too.
- **Real path.** The real system prompt builder, plan catalogue (`tools/server/plan.ts`) and plan validator, tool guidance and the eval runner over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the guidance titles every import "Import every configured review page", an app's too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
