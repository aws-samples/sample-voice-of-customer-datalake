---
item: 7.582.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringObjects.test.tsx::an erasure's engineering run files > shows the versions deleted
digest: a4005d15ed3e3fcf02ff4bd9889313114f917602c93e32eaa44551e47b1921b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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

the counter has no label, so the panel never shows it.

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
     × shows the versions deleted 39ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted
TestingLibraryElementError: Unable to find an element with the text: Engineering run files deleted, every version of each (a run that named the person): 12. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/components/SourcesManager/erasureEngineeringObjects.test.tsx:30:19
```

The failure is the test's own expectation, shown above.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's engineering run files > shows the versions deleted 38ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Shows the versions deleted.
- **Real path.** the admin cannot see that the engineering files were deleted; the erasure's outcome is half reported.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the counter has no label, so the panel never shows it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
