---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/WizardSection.startError.test.tsx::WizardSection start refusals (7.223.00) > gives the documents wizard the documents' refusal, never the remix's
digest: a6773af951e2ee88466637448cd8878b0920df37eb017f3b2147cdfcbe3a0abd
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/WizardSection.startError.test.tsx -t '^WizardSection start refusals \(7\.223\.00\) > gives the documents wizard the documents'"'"' refusal, never the remix'"'"'s$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

The documents wizard is handed the remix's refusal.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/WizardSection.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/WizardSection.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/WizardSection.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/WizardSection.tsx
@@ -120,7 +120,7 @@
         contextConfig={contextConfig}
         docConfig={docConfig}
         generating={generating}
-        startError={docStartError}
+        startError={mergeStartError}
         onContextChange={onContextChange}
         onDocConfigChange={onDocConfigChange}
         onClose={onClose}
```

## Red

```
     × gives the documents wizard the documents' refusal, never the remix's 110ms
 Test Files  1 failed (1)
      Tests  1 failed | 1 skipped (2)
 FAIL  src/pages/ProjectDetail/WizardSection.startError.test.tsx > WizardSection start refusals (7.223.00) > gives the documents wizard the documents' refusal, never the remix's
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/ProjectDetail/WizardSection.startError.test.tsx:65:39
```

The failure is the test's own expectation, shown above.

## Green

After `WizardSection.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/WizardSection.startError.test.tsx > WizardSection start refusals (7.223.00) > gives the documents wizard the documents' refusal, never the remix's 107ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/ProjectDetail/WizardSection.startError.test.tsx > WizardSection start refusals (7.223.00) > gives the documents wizard the documents' refusal, never the remix's 152ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

```
 ✓ src/pages/ProjectDetail/WizardSection.startError.test.tsx > WizardSection start refusals (7.223.00) > gives the documents wizard the documents' refusal, never the remix's 112ms
 Test Files  1 passed (1)
      Tests  1 passed | 1 skipped (2)
```

## Reasons

- **Tests the item.** Gives the documents wizard the documents' refusal, never the remix's.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the documents wizard is handed the remix's refusal), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
