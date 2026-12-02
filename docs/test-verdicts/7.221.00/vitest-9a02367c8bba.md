---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/docStartRetry.test.tsx::the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > keeps the paired title on a retry after the person unticks the type that is running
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/docStartRetry.test.tsx -t '^the PRD \/ PR-FAQ start: refusals are reported and retried alone \(7\.223\.00\) > keeps the paired title on a retry after the person unticks the type that is running$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

A retry's title counts only the types selected now, not the one already running.

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts b/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/useProjectData.ts
@@ -332,7 +332,7 @@
       }
       // The title counts every type selected or already started, so a retry of one keeps the title it had beside
       // the other ("X — PRD"), even if the person unticked the one that is running.
-      const typeCount = new Set([...types, ...alreadyStarted]).size
+      const typeCount = types.length
       return startDocuments(types, alreadyStarted, (docType) => projectsApi.generateDocument(projectId, {
         doc_type: docType, ...base, title: generatedDocTitle(base.title, docType, typeCount, documents),
       }))
```

## Red

```
     × keeps the paired title on a retry after the person unticks the type that is running 125ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > keeps the paired title on a retry after the person unticks the type that is running
AssertionError: expected [ [ 'prd', 'Checkout revamp' ] ] to strictly equal [ [ 'prd', 'Checkout revamp — PRD' ] ]
- Expected
+ Received
-     "Checkout revamp — PRD",
+     "Checkout revamp",
 ❯ src/pages/ProjectDetail/docStartRetry.test.tsx:122:25
```

The failure is the test's own expectation, shown above.

## Green

After `useProjectData.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > keeps the paired title on a retry after the person unticks the type that is running 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > keeps the paired title on a retry after the person unticks the type that is running 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/pages/ProjectDetail/docStartRetry.test.tsx > the PRD / PR-FAQ start: refusals are reported and retried alone (7.223.00) > keeps the paired title on a retry after the person unticks the type that is running 118ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Keeps the paired title on a retry after the person unticks the type that is running.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a retry's title counts only the types selected now, not the one already running), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
