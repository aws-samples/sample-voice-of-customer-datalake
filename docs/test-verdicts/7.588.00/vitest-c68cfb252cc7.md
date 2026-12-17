---
item: 7.588.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringObjects.test.tsx::an erasure's voice sessions > shows the sessions deleted
digest: 62e54c5d9e12c8db1f51a0abcc2533a48af49144142c933fcafb9b412c887266
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 7f2f92c3a
tree: de7c3552c743f6aa6877418e6db8f27991afe55d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's "Fix it first" (08:51 UTC 12-13), its erasure part (voc-lead's 09:07 (a); TENETS.md D5): with -c voicePersonas=true an erasure reaches the voice sessions' scratch.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringObjects.test.tsx -t '^an erasure'"'"'s voice sessions > shows the sessions deleted$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The counter has no label, so the panel shows nothing for it.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -128,7 +128,7 @@
   engineering_runs_under_way: 'counters.engineeringRunsUnderWay',
   engineering_runs_held_by_child: 'counters.engineeringRunsHeld',
   engineering_objects_erased: 'counters.engineeringObjects',
-  voice_sessions_erased: 'counters.voiceSessions',
+  voice_sessions_erased: null, // voc-eval break
   engineering_rows_marked: 'counters.engineeringRows',
   project_ids_malformed: null,
   unscoped_rows_skipped: 'counters.unscopedRows',
```

## Red

```
     × shows the sessions deleted 38ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted
TestingLibraryElementError: Unable to find an element with the text: Voice sessions deleted, every version of their files (their evidence cited an erased review): 3. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to ma
 ❯ src/components/SourcesManager/erasureEngineeringObjects.test.tsx:70:19
```

## Green

After `erasureParts.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 37ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 35ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 35ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Shows the sessions deleted.
- **Real path.** An admin is never told that voice sessions were deleted.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the counter has no label, so the panel shows nothing for it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 at 7f2f92c3a with voc-mp-g's CodeQL patch applied (unstaged): the patch edited this test's file (its counter pattern, escaped in full), which moved its digest. The Break is the earlier verdict's own; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
