---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx::ProjectDetail: the PRD / PR-FAQ start (7.223.00) > asks only for the refused type when Generate is clicked again
digest: fea70c751d337a078fd98ff6dd526cc019dbe2953ee8403e34b37e3ed6959275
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx -t '^ProjectDetail: the PRD \/ PR-FAQ start \(7\.223\.00\) > asks only for the refused type when Generate is clicked again$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

Generate again starts with nothing marked started (the last refusal's started types not passed).

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
@@ -288,7 +288,7 @@
         }}
         onSubmitDoc={() => {
           // A retry asks only for the types the last attempt did not start (docStarts.ts).
-          wizard.setGenerating('doc'); docMut.mutate(startedSoFar(docMut.error))
+          wizard.setGenerating('doc'); docMut.mutate()
         }}
         onSubmitMerge={() => {
           wizard.setGenerating('merge'); mergeMut.mutate()
```

## Red

```
     × asks only for the refused type when Generate is clicked again 685ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > asks only for the refused type when Generate is clicked again
AssertionError: expected [ 'prfaq', 'prd' ] to strictly equal [ 'prd' ]
- Expected
+ Received
+   "prfaq",
 ❯ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx:94:30
```

The failure is the test's own expectation, shown above.

## Green

After `ProjectDetail.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > asks only for the refused type when Generate is clicked again 682ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > asks only for the refused type when Generate is clicked again 653ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > asks only for the refused type when Generate is clicked again 674ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Asks only for the refused type when Generate is clicked again.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (generate again starts with nothing marked started (the last refusal's started types not passed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
