---
item: 7.338.00
test: voc-datalake/frontend/src/components/SourcesManager/sourceDraft.test.ts::newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it
digest: 6f42d899cb0878c70d2cc99b418e2f39978ee81d7012f2a464cfc2fde28669d7
verdict: ACCEPT
evaluator: voc-eval/232
author: voc-mp-e/author
sha: dcf96b117
tree: 3986cfb25db4fa73eae6325aef677a866bc1f566
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.324.00 to 7.330.00's deferred follow-ups, fixes only: the synth's advice on a transient SSM read failure puts a retry first; the source id `asks`, the partition of an erasure's records of the asks, is reserved in the web app's source editor as in the API.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/sourceDraft.test.ts -t '^newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the commit's tree (the `tree` above). Recorded at dcf96b117.

## Break

The web app no longer refuses `asks` as a new id (the base answers null).

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts b/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
--- a/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
+++ b/voc-datalake/frontend/src/components/SourcesManager/sourceDraft.ts
@@ -122,6 +122,6 @@
   if (!SOURCE_ID_RE.test(id)) return PROBLEMS.idFormat.messageKey
   if (draft.some((d) => d.profile.id === id)) return PROBLEMS.idDuplicate.messageKey
   if (RESERVED_SOURCE_IDS.has(id)) return PROBLEMS.idReserved.messageKey
-  if (RECORD_SOURCE_IDS.has(id)) return PROBLEMS.idReservedRecords.messageKey
+  if (RECORD_SOURCE_IDS.has(`${id}_`)) return PROBLEMS.idReservedRecords.messageKey
   return null
 }
```

## Red

```
     × refuses asks as a new id: an erasure files its records of the asks under it 4ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it
AssertionError: expected null to be 'components:sourcesManager.problems.id…' // Object.is equality
- Expected:
+ Received:
 ❯ src/components/SourcesManager/sourceDraft.test.ts:26:38
```

The failure is the test's own expectation, shown above.

## Green

After `sourceDraft.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Refuses asks as a new id: an erasure files its records of the asks under it.
- **Real path.** The real source editor's draft rules (`sourceDraft.ts` `newIdProblem`); nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the web app no longer refuses `asks` as a new id (the base answers null)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
