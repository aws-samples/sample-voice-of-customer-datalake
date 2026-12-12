---
item: 7.569.00
test: voc-datalake/frontend/src/api/sourcesStatusSchema.test.ts::normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > reads a non-object answer as a failed toggle that closed nothing
digest: 89f9dd3fa5d3411b4f5f6877b5b44579f7e1a90c2f40e388fcd74ee91a31c3a6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 76fb3cb56
tree: b9d891bcfc2265b575212a062d3686630a6b1c9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice E, the web app (docs/multi-workspace.md (e4), "E, owed").

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/sourcesStatusSchema.test.ts -t '^normalizeToggleSource \(a source enabled or disabled, and the breaker an enable closed\) > reads a non-object answer as a failed toggle that closed nothing$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 76fb3cb56 (the `tree` above), nothing overlaid, recorded at 76fb3cb56.

## Break

An unreadable toggle answer is read as one that left the source enabled.

```diff
diff --git a/voc-datalake/frontend/src/api/sourcesStatusSchema.ts b/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
--- a/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
+++ b/voc-datalake/frontend/src/api/sourcesStatusSchema.ts
@@ -82,7 +82,7 @@
 
 const ToggleSourceSchema = z
   .looseObject({ ...SCHEDULE_ANSWER, message: optionalString })
-  .catch(() => ({ ...FAILED_ANSWER }))
+  .catch(() => ({ ...FAILED_ANSWER, enabled: true })) // voc-eval break
 
 /**
  * `PUT /sources/{source}/enable` or `/disable` (api/integrations_handler.py). `circuit` is the deployment's breaker an
```

## Red

```
     × reads a non-object answer as a failed toggle that closed nothing 7ms
 Test Files  1 failed (1)
      Tests  1 failed | 17 skipped (18)
 FAIL  src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > reads a non-object answer as a failed toggle that closed nothing
AssertionError: expected { success: false, source: '', …(1) } to strictly equal { success: false, source: '', …(1) }
- Expected
+ Received
-   "enabled": false,
+   "enabled": true,
 ❯ src/api/sourcesStatusSchema.test.ts:89:43
```

The failure is the test's own expectation, shown above.

## Green

After `sourcesStatusSchema.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > reads a non-object answer as a failed toggle that closed nothing 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > reads a non-object answer as a failed toggle that closed nothing 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

```
 ✓ src/api/sourcesStatusSchema.test.ts > normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed) > reads a non-object answer as a failed toggle that closed nothing 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 17 skipped (18)
```

## Reasons

- **Tests the item.** Reads a non-object answer as a failed toggle that closed nothing.
- **Real path.** The real normalizeToggleSource and its zod fallback on 'oops'; nothing is stubbed.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an unreadable toggle answer is read as one that left the source enabled), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
