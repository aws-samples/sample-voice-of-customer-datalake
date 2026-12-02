---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx::ProjectDetail: the PRD / PR-FAQ start (7.223.00) > clears the refusal when the wizard is closed and opened again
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx -t '^ProjectDetail: the PRD \/ PR-FAQ start \(7\.223\.00\) > clears the refusal when the wizard is closed and opened again$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

Closing a wizard does not clear the starts' refusals.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/ProjectDetail.tsx
@@ -278,7 +278,7 @@
         onMergeConfigChange={wizard.setMergeConfig}
         onClose={() => {
           // A refusal belongs to the attempt it answered, not to the next opening.
-          resetStarts(); wizard.resetWizard()
+          wizard.resetWizard()
         }}
         onSubmitPersona={() => {
           wizard.setGenerating('personas'); personaMut.mutate()
```

## Red

```
     × clears the refusal when the wizard is closed and opened again 1018ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > clears the refusal when the wizard is closed and opened again
Error: expect(element).not.toBeInTheDocument()
expected document not to contain element, found <div
 ❯ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx:106:62
```

The failure is the test's own expectation, shown above.

## Green

After `ProjectDetail.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > clears the refusal when the wizard is closed and opened again 1040ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > clears the refusal when the wizard is closed and opened again 1023ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/pages/ProjectDetail/ProjectDetail.docStart.test.tsx > ProjectDetail: the PRD / PR-FAQ start (7.223.00) > clears the refusal when the wizard is closed and opened again 1024ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Clears the refusal when the wizard is closed and opened again.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (closing a wizard does not clear the starts' refusals), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
