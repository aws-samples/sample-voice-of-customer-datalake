---
item: 7.588.00
test: voc-datalake/frontend/src/components/SourcesManager/erasureEngineeringObjects.test.tsx::an erasure's voice sessions > shows the sessions deleted
digest: a4005d15ed3e3fcf02ff4bd9889313114f917602c93e32eaa44551e47b1921b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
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
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted
TestingLibraryElementError: Unable to find an element with the text: Voice sessions deleted, every version of their files (their evidence cited an erased review): 3. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/components/SourcesManager/erasureEngineeringObjects.test.tsx:56:19
```

The failure is the test's own expectation, shown above.

## Green

After `erasureParts.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/SourcesManager/erasureEngineeringObjects.test.tsx > an erasure's voice sessions > shows the sessions deleted 36ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Shows the sessions deleted.
- **Real path.** An admin is never told that voice sessions were deleted.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the counter has no label, so the panel shows nothing for it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
