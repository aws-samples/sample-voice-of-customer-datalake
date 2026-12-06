---
item: 7.338.00
test: voc-datalake/frontend/src/components/SourcesManager/sourceDraft.test.ts::newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it
digest: c9b954d255e8da7ea1fdddbf44986eb82889e6c7c3ca87ffbb63876d30481dc9
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-e/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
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
@@ -129,6 +129,6 @@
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
      Tests  1 failed | 8 skipped (9)
 FAIL  src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it
AssertionError: expected null to be 'components:sourcesManager.problems.id…' // Object.is equality
- Expected:
+ Received:
 ❯ src/components/SourcesManager/sourceDraft.test.ts:26:38
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

```
✓ src/components/SourcesManager/sourceDraft.test.ts > newIdProblem > refuses asks as a new id: an erasure files its records of the asks under it 1ms
 Test Files  1 passed (1)
      Tests  1 passed | 8 skipped (9)
```

## Reasons

- **Tests the item.** Refuses asks as a new id: an erasure files its records of the asks under it.
- **Real path.** The real source editor's draft rules (`sourceDraft.ts` `newIdProblem`); nothing of the rule under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the web app no longer refuses `asks` as a new id (the base answers null)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.338.00: 7.390.00 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the file as it is now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
