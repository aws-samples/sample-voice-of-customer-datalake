---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/docStartRetry.test.tsx::the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > retries only the refused one, under the title it had beside the other
digest: 41f766600c3ec0c8be250f3e892df66c6fd073b51ee3bb29f509004fa01b167b
verdict: ACCEPT
evaluator: voc-eval/128
author: voc-mp-e/author
sha: 4e42b3a02
tree: a777314fb499da6b288403918b8883425867861f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refused PRD, PR/FAQ or remix start no longer fails silently: the wizard stays open and its final step shows the server's reason, or a reason-free retry line for a network failure. PRD and PR/FAQ settle each on its own: a refusal is named, the started job runs (the jobs list wakes for it), and a retry asks only for the types not started, under the title each had beside the other; a start that throws before it sends is that type's failure. Closing a wizard clears every start's refusal.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/docStartRetry.test.tsx -t '^the PRD \/ PR-FAQ start: refusals are reported and retried alone \(7\.223\.00\) > retries only the refused one, under the title it had beside the other$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

A retry asks again for every selected type, the ones already started too.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts b/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
@@ -44,7 +44,7 @@
   alreadyStarted: readonly DocType[],
   start: (docType: DocType) => Promise<R>,
 ): Promise<R[]> {
-  const pending = selected.filter((docType) => !alreadyStarted.includes(docType))
+  const pending = selected
   // Each request settles on its own: its refusal, or a throw before it sends anything, is caught as that type's
   // outcome, so none can reject and every one is waited for (Promise.allSettled's semantics, each type kept).
   const outcomes = await Promise.all(pending.map(async (docType): Promise<Settled<R>> => {
```

## Red

```
     × retries only the refused one, under the title it had beside the other 129ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > retries only the refused one, under the title it had beside the other
AssertionError: expected [ …(2) ] to strictly equal [ [ 'prd', 'Checkout revamp — PRD' ] ]
- Expected
+ Received
+   [
+     "prfaq",
+     "Checkout revamp — PR/FAQ",
+   ],
 ❯ src/pages/ProjectDetail/docStartRetry.test.tsx:111:25
```

The failure is the test's own expectation, shown above.

## Green

After `docStarts.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > retries only the refused one, under the title it had beside the other 123ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > retries only the refused one, under the title it had beside the other 121ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > retries only the refused one, under the title it had beside the other 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Retries only the refused one, under the title it had beside the other.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a retry asks again for every selected type, the ones already started too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
