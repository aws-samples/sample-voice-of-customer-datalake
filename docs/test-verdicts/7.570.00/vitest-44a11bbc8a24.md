---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap
digest: b28b7ae29ee1e031c34be1da0377e9cb1e608a2b3e7203cdef9a1a54763cdc08
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 25bdf7c73
tree: 028bb3d35e3f3f2d2a8644151d8770bffa8e46ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's Sources item (docs/multi-workspace.md (e4), owed before run --apply is lifted), right after slice E.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

The cap counts every row, kept-forever ones too, so 50 kept-forever profiles plus one window are refused as more than 50 windows.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -42,7 +42,7 @@
 /** What stops a Save: more windows than the platform takes (rows kept forever send none, so only the others count),
  *  then a window's days or legal basis, as on a profile. */
 function windowsProblem(rows: readonly DraftProfile[]): ReturnType<typeof draftProblem> {
-  const sending = rows.filter((row) => !row.keepForever)
+  const sending = rows // voc-eval break
   if (sending.length > MAX_RETENTION_WINDOWS) return { messageKey: TOO_MANY_WINDOWS, params: { max: MAX_RETENTION_WINDOWS } }
   return draftProblem(sending)
 }
```

## Red

```
     × saves a window beside 50 profiles kept forever, as only windows count towards the cap 5243ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap
AssertionError: expected [] to strictly equal [ { windows: [ { …(3) } ] } ]
- Expected
+ Received
- [
-   {
-     "windows": [
-       {
-         "id": "workspace_only",
-         "retention_days": 120,
-         "retention_legal_basis": "Workspace terms",
-       },
-     ],
-   },
- ]
+ []
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:122:69
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

After `RetentionWindowsEditor.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap 243ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap 243ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > saves a window beside 50 profiles kept forever, as only windows count towards the cap 244ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Saves a window beside 50 profiles kept forever, as only windows count towards the cap.
- **Real path.** The real editor and its problem check run on the routed profiles and windows; fetchApi is the stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the cap counts every row, kept-forever ones too, so 50 kept-forever profiles plus one window are refused as more than 50 windows), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
