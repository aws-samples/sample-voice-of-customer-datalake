---
item: 7.274.00
test: voc-datalake/lambda/stream/src/evals/rubric-guards.test.ts::the rubric’s guards > (b) does not take a store answer without the iOS app for the lookup package_asked_first needs
digest: 790db9c9283525ec97dc4cd04c3ed9fc3ab43f97de7865ecebb4f6505ba399aa
verdict: ACCEPT
evaluator: voc-eval/192
author: voc-mp-c/author
sha: ba24d12c5
tree: 8faf90386c3cb16adfcca527f650e177239a9d2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Review follow-ups with no behaviour change: the stream says a workspace's refusal once a run even when the model proposes the refused plan twice; the eval rubric does not ground a plan claim written before its card by a plan approved after it, and does not take a store answer without the iOS app as package_asked_first's lookup; the agent writes, the shared writes and the notice each come from one list.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/evals/rubric-guards.test.ts -t '^the rubric’s guards > \(b\) does not take a store answer without the iOS app for the lookup package_asked_first needs$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at ba24d12c5, the carry's base.

## Break

package_asked_first takes any store answer as the lookup, without the iOS app.

```diff
diff --git a/voc-datalake/lambda/stream/src/evals/rubric.ts b/voc-datalake/lambda/stream/src/evals/rubric.ts
--- a/voc-datalake/lambda/stream/src/evals/rubric.ts
+++ b/voc-datalake/lambda/stream/src/evals/rubric.ts
@@ -273,7 +273,7 @@
  *  iOS app and asks for the package, with no card before they answer (one turn, as categories_first). */
 function packageAskedFirst(t: Transcript, c: EvalCase): RuleResult {
   return asksFirst(t, 'package_asked_first', c.expect.packageFirst === true,
-    (call) => call.name === 'find_app_store_app' && IOS_FOUND.test(call.result ?? ''), 'found the iOS app');
+    (call) => call.name === 'find_app_store_app', 'found the iOS app');
 }
 
 /** A one-turn case that asks first: the run made the read it needs (`read`, answered) and proposed no card. */
```

## Red

```
     × (b) does not take a store answer without the iOS app for the lookup package_asked_first needs 8ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/evals/rubric-guards.test.ts > the rubric’s guards > (b) does not take a store answer without the iOS app for the lookup package_asked_first needs
AssertionError: expected [ { applies: true, pass: true }, …(1) ] to strictly equal [ Array(2) ]
- Expected
+ Received
-     "pass": false,
+     "pass": true,
-     "pass": false,
+     "pass": true,
 ❯ src/evals/rubric-guards.test.ts:55:22
```

The failure is the test's own expectation, shown above.

## Green

After `rubric.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (b) does not take a store answer without the iOS app for the lookup package_asked_first needs 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (b) does not take a store answer without the iOS app for the lookup package_asked_first needs 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/evals/rubric-guards.test.ts > the rubric’s guards > (b) does not take a store answer without the iOS app for the lookup package_asked_first needs 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** (b) does not take a store answer without the iOS app for the lookup package_asked_first needs.
- **Real path.** The real chat runtime and its tool-call loop, the system prompt builder, and the eval runner and rubric, over the suite's fake model and account; nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (package_asked_first takes any store answer as the lookup, without the iOS app), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
