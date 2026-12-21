---
item: 7.236.00
test: voc-datalake/lambda/stream/src/plan-step/run-step.test.ts::preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent
digest: aef8dd54cfaf36639afde62c8c06bfaecd20d4a4f068044a2bb73151eea73a97
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
@@ -158,7 +158,7 @@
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

## Green

After `write-step.ts` was copied back and compared byte-identical, three runs:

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

```
 ✓ src/plan-step/run-step.test.ts > preconditions, fallbacks and admin gating > how a failure may be retried (the conductor offers one retry: plan_execution.py _record_failed) > a write the API could not take (unavailable) carries the exact write it sent 10ms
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
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
