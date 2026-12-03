---
item: 7.234.00
test: voc-datalake/frontend/src/assistant/approvals/PlanCards.test.tsx::run_source / build_prototype / cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/PlanCards.test.tsx -t '^run_source \/ build_prototype \/ cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

The run's row is never read back: every start is "Started".

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
--- a/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
+++ b/voc-datalake/frontend/src/assistant/approvals/planExecutors.ts
@@ -79,7 +79,7 @@
 export async function runSource(args: RunSourceArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
   const executionId = await startedRunId(args.source)
   refreshAfterWrite(ctx, keysFor.sourceRuns())
-  const record = await runRecord(args.source, executionId)
+  const record = 'recorded'
   if (record === 'not-found') throw new RelayedFailureError(runNotFoundMessage(args.source, executionId))
   return {
     summary: record === 'recorded'
```

## Red

```
     × run_source starts the source run, reads its run row back and resumes with its execution id 141ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id
AssertionError: expected "getSourceRunStatus" to be called with arguments: [ 'app_reviews_ios', …(2) ]
 ❯ src/assistant/approvals/PlanCards.test.tsx:132:18
```

The failure is the test's own expectation, shown above.

## Green

After `planExecutors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id 139ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id 127ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/assistant/approvals/PlanCards.test.tsx > run_source / build_prototype / cancel_plan cards > run_source starts the source run, reads its run row back and resumes with its execution id 151ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Run_source starts the source run, reads its run row back and resumes with its execution id.
- **Real path.** The real approval card (`renderApprovalCard` over the plan executors) and the real `api` client, with the app's own English strings; only `fetchApi`'s routes (and, for the read-back, `api.getSourceRunStatus`) are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the run's row is never read back: every start is "Started"), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
