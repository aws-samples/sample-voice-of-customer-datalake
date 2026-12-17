---
item: 7.582.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringObjects.test.tsx::an erasure's engineering run files > shows the versions deleted
digest: 62e54c5d9e12c8db1f51a0abcc2533a48af49144142c933fcafb9b412c887266
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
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

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/erasureEngineeringObjects.test.tsx -t '^an erasure'"'"'s engineering run files > shows the versions deleted$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to ad1817090 with its staged landing fix (the `tree` above), recorded at ad1817090.

## Break

The counter has no label, so the panel never shows it.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/erasureParts.tsx
@@ -127,7 +127,7 @@
   engineering_actors_cleared: 'counters.engineeringActors',
   engineering_runs_under_way: 'counters.engineeringRunsUnderWay',
   engineering_runs_held_by_child: 'counters.engineeringRunsHeld',
-  engineering_objects_erased: 'counters.engineeringObjects',
+  engineering_objects_erased: null,  // voc-eval break
   voice_sessions_erased: 'counters.voiceSessions',
   engineering_rows_marked: 'counters.engineeringRows',
   project_ids_malformed: null,
```

## Red

```
     × shows the versions deleted 37ms
 Test Files  1 failed (1)
      Tests  1 failed | 6 skipped (7)
 FAIL  src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted
TestingLibraryElementError: Unable to find an element with the text: Engineering run files deleted, every version of each (a run that named the person): 12. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your m
 ❯ src/components/SourcesManager/erasureEngineeringObjects.test.tsx:45:19
```

## Green

After `erasureParts.tsx` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 35ms
 Test Files  1 passed (1)
      Tests  1 passed | 6 skipped (7)
```

## Reasons

- **Tests the item.** Shows the versions deleted.
- **Real path.** the admin cannot see that the engineering files were deleted; the erasure's outcome is half reported.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the counter has no label, so the panel never shows it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 at 7f2f92c3a with voc-mp-g's CodeQL patch applied (unstaged): the patch edited this test's file (its counter pattern, escaped in full), which moved its digest. The Break is the earlier verdict's own; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
