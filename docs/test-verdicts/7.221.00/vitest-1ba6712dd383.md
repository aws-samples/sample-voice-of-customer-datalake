---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/DocWizard.startError.test.tsx::DocWizard start failure (7.223.00) > names the refused type with the server's reason, and says the other is running
digest: c2c93371eb351f92f38d7920beea7faa7181aa4bfb49ff5c2065e34a618e5338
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/DocWizard.startError.test.tsx -t '^DocWizard start failure \(7\.223\.00\) > names the refused type with the server'"'"'s reason, and says the other is running$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

The types that started are never said to be running.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
--- a/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/Wizards.tsx
@@ -115,7 +115,7 @@
           </p>
         )
       })}
-      {error.started.map((docType) => (
+      {([] as DocType[]).map((docType) => (
         <p key={docType} className="text-muted">
           {t('wizards.docStartedRunning', { docType: t(DOC_TYPE_LABEL_KEY[docType]) })}
         </p>
```

## Red

```
     × names the refused type with the server's reason, and says the other is running 149ms
 Test Files  1 failed (1)
      Tests  1 failed | 3 skipped (4)
 FAIL  src/pages/ProjectDetail/DocWizard.startError.test.tsx > DocWizard start failure (7.223.00) > names the refused type with the server's reason, and says the other is running
Error: expect(element).toHaveTextContent()
Expected element to have text content:
Received:
 ❯ src/pages/ProjectDetail/DocWizard.startError.test.tsx:51:19
```

The failure is the test's own expectation, shown above.

## Green

After `Wizards.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/DocWizard.startError.test.tsx > DocWizard start failure (7.223.00) > names the refused type with the server's reason, and says the other is running 142ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/ProjectDetail/DocWizard.startError.test.tsx > DocWizard start failure (7.223.00) > names the refused type with the server's reason, and says the other is running 132ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

```
 ✓ src/pages/ProjectDetail/DocWizard.startError.test.tsx > DocWizard start failure (7.223.00) > names the refused type with the server's reason, and says the other is running 164ms
 Test Files  1 passed (1)
      Tests  1 passed | 3 skipped (4)
```

## Reasons

- **Tests the item.** Names the refused type with the server's reason, and says the other is running.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the types that started are never said to be running), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
