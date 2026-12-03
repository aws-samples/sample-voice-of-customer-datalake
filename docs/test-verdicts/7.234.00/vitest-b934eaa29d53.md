---
item: 7.234.00
test: voc-datalake/frontend/src/api/sourceRunsApi.test.ts::startSourceRun > throws when the answer carries no usable execution id, never answering an empty id
digest: 06d5619c3db703f04cf19ac7c60bb371ebe3b3d294e73cd5c2fac3b2268e04a7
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/api/sourceRunsApi.test.ts -t '^startSourceRun > throws when the answer carries no usable execution id, never answering an empty id$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at f89cd5cd8, the carry's base.

## Break

An answer without a run id is taken as a run with an empty id.

```diff
diff --git a/voc-datalake/frontend/src/api/sourceRunsApi.ts b/voc-datalake/frontend/src/api/sourceRunsApi.ts
--- a/voc-datalake/frontend/src/api/sourceRunsApi.ts
+++ b/voc-datalake/frontend/src/api/sourceRunsApi.ts
@@ -27,6 +27,5 @@
 export async function startSourceRun(source: string): Promise<{ execution_id: string }> {
   const raw = await fetchApi<unknown>(`/sources/${encodeURIComponent(source)}/run`, post(), runScope(source))
   const executionId = parseRunStarted(raw)
-  if (executionId === undefined) throw new RunNotStartedError(source)
-  return { execution_id: executionId }
+  return { execution_id: executionId ?? '' }
 }
```

## Red

```
     × throws when the answer carries no usable execution id, never answering an empty id 6ms
     × throws when the answer carries no usable execution id, never answering an empty id 1ms
     × throws when the answer carries no usable execution id, never answering an empty id 1ms
     × throws when the answer carries no usable execution id, never answering an empty id 0ms
 Test Files  1 failed (1)
      Tests  4 failed | 2 skipped (6)
 FAIL  src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id
 FAIL  src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id
 FAIL  src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id
 FAIL  src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id
AssertionError: promise resolved "{ execution_id: '' }" instead of rejecting
- Expected
+ Received
- Error {
-   "message": "rejected promise",
+ {
+   "execution_id": "",
 ❯ src/api/sourceRunsApi.test.ts:33:26
```

The failure is the test's own expectation, shown above.

## Green

After `sourceRunsApi.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/api/sourceRunsApi.test.ts > startSourceRun > throws when the answer carries no usable execution id, never answering an empty id 3ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Throws when the answer carries no usable execution id, never answering an empty id. (Every case of the test shares this title; all pass in each green run.)
- **Real path.** The real approval card (`renderApprovalCard` over the plan executors) and the real `api` client, with the app's own English strings; only `fetchApi`'s routes (and, for the read-back, `api.getSourceRunStatus`) are stubs answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an answer without a run id is taken as a run with an empty id), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
