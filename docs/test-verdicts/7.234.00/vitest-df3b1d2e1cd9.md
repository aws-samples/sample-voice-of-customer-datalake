---
item: 7.234.00
test: voc-datalake/frontend/src/assistant/approvals/PlanCards.test.tsx::run_source / build_prototype / cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started
digest: 636e479ef487952bc1c57f239e0212565961ec028ee0796525cc0baaee18b60b
verdict: ACCEPT
evaluator: voc-eval/142
author: voc-mp-e/author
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/PlanCards.test.tsx -t '^run_source \/ build_prototype \/ cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

The run is read back in the current workspace, not where it was started.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
--- a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
+++ b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
@@ -52,7 +52,7 @@
  */
 async function runRecord(source: string, executionId: string): Promise<'recorded' | 'not-found' | 'unreadable'> {
   try {
-    const raw = await api.getSourceRunStatus(source, { executionId }, runScope(source))
+    const raw = await api.getSourceRunStatus(source, { executionId })
     if (raw.status === 'never_run') return 'not-found'
     const record = parseRunRecord(raw)
     if (record === null || record.status === 'unknown' || record.execution_id === undefined) return 'unreadable'
```

## Red

```
     × run_source of an S3 import reads its run back in the deployment, where it started 137ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started
AssertionError: expected "getSourceRunStatus" to be called with arguments: [ 's3_import', …(2) ]
Received:
-   "deployment",
 ❯ src/assistant/approvals/PlanCards.test.tsx:178:18
```

The failure is the test's own expectation, shown above.

## Green

After `planExecutors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started 135ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started 137ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source of an S3 import reads its run back in the deployment, where it started 131ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Run_source of an S3 import reads its run back in the deployment, where it started.
- **Real path.** The real approval card (`renderApprovalCard` over the plan executors) and the real `api` client, with the app's own English strings; only `fetchApi`'s routes (and, for the read-back, `api.getSourceRunStatus`) are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the run is read back in the current workspace, not where it was started), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
