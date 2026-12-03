---
item: 7.236.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.test.ts::preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent
digest: ba7ed1a6e54b4ca9f5961b8b1fb6acc89151d9c3b7dbb4770ecb93ab1bacdb1b
verdict: ACCEPT
evaluator: voc-eval/144
author: voc-mp-d/author
sha: 71a653659
tree: c6e757b962b3f5928672a010b57fc91e22daebc6
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A failed plan step says why and offers one retry: the first failure a retry may get past (a write the API could not take, a timeout, the state machine's error) pauses the step on its one retry, its dependents waiting; a pinned retry re-sends exactly the write it sent (or the write the approver approved); refusals that would repeat are final, with no retry offered; a declined retry, a second failure or 30 minutes without an answer fails the step with its error, redacted and trimmed in the step, the journal and the summary; the web app shows the retry with its own copy, warns when a pinned retry writes again, and announces it as a failure, not an approval.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/lambda/stream vitest run --root voc-datalake/lambda/stream src/plan-step/run-step.test.ts -t '^preconditions, fallbacks and admin gating > how a failure may be retried \(the conductor offers one retry: plan_execution\.py _record_failed\) > a write the API could not take \(unavailable\) carries the exact write it sent$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` and `lambda` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 71a653659, the carry's base.

## Break

A write the API could not take (unavailable) is final, with no write carried.

```diff
diff --git a/voc-datalake/lambda/stream/src/plan-step/write-step.ts b/voc-datalake/lambda/stream/src/plan-step/write-step.ts
--- a/voc-datalake/lambda/stream/src/plan-step/write-step.ts
+++ b/voc-datalake/lambda/stream/src/plan-step/write-step.ts
@@ -153,7 +153,7 @@
     return result.status === 'failed' ? finalFailure(result.error) : result;
   } catch (error) {
     if (error instanceof WriteRequestError) return finalFailure(`The write could not be built: ${error.message}`);
-    if (isAssistantToolError(error) && error.code !== 'unavailable') return finalFailure(describeToolError(error));
+    if (isAssistantToolError(error)) return finalFailure(describeToolError(error));
     return failed(describeToolError(error), { tried: { tool: toolName, args, fingerprint: canonicalWriteFingerprint(toolName, args) } });
   }
 }
```

## Red

```
       × a write the API could not take (unavailable) carries the exact write it sent 15ms
 Test Files  1 failed (1)
      Tests  1 failed | 53 skipped (54)
 FAIL  src/plan-step/run-step.test.ts > preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent
AssertionError: expected { status: 'failed', …(3) } to strictly equal { status: 'failed', …(3) }
- Expected
+ Received
+   "final": true,
-   "tried": {
-     "args": {
-       "name": "Ancillaries",
-     },
-     "fingerprint": "62911ca96cc54d7b3eab61c457ca2a48c0ea61ee223cf4036ea9925c5914217a",
-     "tool": "create_project",
-   },
 ❯ src/plan-step/run-step.test.ts:310:56
```

The failure is the test's own expectation, shown above.

## Green

After `write-step.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/plan-step/run-step.test.ts > preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent 10ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

```
 ✓ src/plan-step/run-step.test.ts > preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

```
 ✓ src/plan-step/run-step.test.ts > preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent 9ms
 Test Files  1 passed (1)
      Tests  1 passed | 53 skipped (54)
```

## Reasons

- **Tests the item.** A write the API could not take (unavailable) carries the exact write it sent.
- **Real path.** The real `runPlanStep` over a write step, the real catalogue and write tools; only the domain API invoker and Bedrock are fakes answering as they do.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a write the API could not take (unavailable) is final, with no write carried), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
