---
item: 7.234.00
test: voc-datalake/frontend/src/assistant/approvals/PlanCards.test.tsx::run_source / build_prototype / cancel_plan cards > a 500 refusing the run (its row could not be written) is a failure, with no read-back
digest: 636e479ef487952bc1c57f239e0212565961ec028ee0796525cc0baaee18b60b
verdict: ACCEPT
evaluator: voc-eval/142
author: voc-lead-3h/b2land
sha: f89cd5cd8
tree: 3f64c5cc341eda5473cac642f4ff6d0be90e5dcc
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A connector run is said to have started only once its run record is written: `POST /sources/{source}/run` writes the `SOURCE_RUN#` row first and, when it cannot (no aggregates table, or the write fails), answers a 500 saying the run was not started and invokes nothing; the approval card reads the run's row back where it was started and says "Started" only when it is there.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/PlanCards.test.tsx -t '^run_source \/ build_prototype \/ cancel_plan cards > a 500 refusing the run \(its row could not be written\) is a failure, with no read-back$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

A start the server refused is swallowed: the card goes on with an empty run id and reads it back.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
--- a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
+++ b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
@@ -68,7 +68,7 @@
     return (await startSourceRun(source)).execution_id
   } catch (error) {
     if (error instanceof RunNotStartedError) throw new RelayedFailureError(error.message)
-    throw error
+    return ''
   }
 }
 
```

## Red

```
     × a 500 refusing the run (its row could not be written) is a failure, with no read-back 130ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > a 500 refusing the run (its row could not be written) is a failure, with no read-back
AssertionError: expected 'The app_reviews_ios import was asked …' to be 'The request failed (HTTP 500).' // Object.is equality
Expected: "The request failed (HTTP 500)."
Received: "The app_reviews_ios import was asked to start (execution ), but its run record was not found, so it may not have been recorded. Check the source's last run on Data sources before running it again."
 ❯ src/assistant/approvals/PlanCards.test.tsx:187:36
```

The failure is the test's own expectation, shown above.

## Green

After `planExecutors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > a 500 refusing the run (its row could not be written) is a failure, with no read-back 132ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > a 500 refusing the run (its row could not be written) is a failure, with no read-back 129ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > a 500 refusing the run (its row could not be written) is a failure, with no read-back 130ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** A 500 refusing the run (its row could not be written) is a failure, with no read-back.
- **Real path.** The real approval card (`renderApprovalCard` over the plan executors) and the real `api` client, with the app's own English strings; only `fetchApi`'s routes (and, for the read-back, `api.getSourceRunStatus`) are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a start the server refused is swallowed: the card goes on with an empty run id and reads it back), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
