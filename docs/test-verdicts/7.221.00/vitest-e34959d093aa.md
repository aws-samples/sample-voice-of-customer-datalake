---
item: 7.221.00
test: voc-datalake/frontend/src/pages/ProjectDetail/docStarts.test.ts::startDocuments > names a type whose start throws before it sends anything, never dropping it
digest: 12d88392912248a66e4594a79f9b955962478e46801b1e1ae9410c245caeebc1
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/ProjectDetail/docStarts.test.ts -t '^startDocuments > names a type whose start throws before it sends anything, never dropping it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5 prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose `voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at 4e42b3a02, the carry's base.

## Break

A start that throws before it sends escapes the type's catch (the request called outside the try).

```diff
diff --git a/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts b/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
--- a/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
+++ b/voc-datalake/frontend/src/pages/ProjectDetail/docStarts.ts
@@ -48,8 +48,9 @@
   // Each request settles on its own: its refusal, or a throw before it sends anything, is caught as that type's
   // outcome, so none can reject and every one is waited for (Promise.allSettled's semantics, each type kept).
   const outcomes = await Promise.all(pending.map(async (docType): Promise<Settled<R>> => {
+    const sent = start(docType)
     try {
-      return { docType, value: await start(docType) }
+      return { docType, value: await sent }
     } catch (error: unknown) {
       return { docType, error, refused: true }
     }
```

## Red

```
     × names a type whose start throws before it sends anything, never dropping it 6ms
 Test Files  1 failed (1)
      Tests  1 failed | 4 skipped (5)
 FAIL  src/pages/ProjectDetail/docStarts.test.ts > startDocuments > names a type whose start throws before it sends anything, never dropping it
AssertionError: expected Error: no title to strictly equal DocStartError: not started: prd { …(2) }
- Expected
+ Received
- DocStartError {
-   "message": "not started: prd",
-   "failures": [
-     {
-       "docType": "prd",
-       "error": Error {
+ Error {
-       },
-     },
-   ],
-   "started": [
-     "prfaq",
-   ],
-   "name": "DocStartError",
 ❯ src/pages/ProjectDetail/docStarts.test.ts:44:21
```

The failure is the test's own expectation, shown above.

## Green

After `docStarts.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/ProjectDetail/docStarts.test.ts > startDocuments > names a type whose start throws before it sends anything, never dropping it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/docStarts.test.ts > startDocuments > names a type whose start throws before it sends anything, never dropping it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

```
 ✓ src/pages/ProjectDetail/docStarts.test.ts > startDocuments > names a type whose start throws before it sends anything, never dropping it 2ms
 Test Files  1 passed (1)
      Tests  1 passed | 4 skipped (5)
```

## Reasons

- **Tests the item.** Names a type whose start throws before it sends anything, never dropping it.
- **Real path.** The real wizard components, `useProjectData`'s starts and `startDocuments`, with the app's own English strings; only the API client (`projectsApi`) is a mock answering as the API does.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a start that throws before it sends escapes the type's catch (the request called outside the try)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
