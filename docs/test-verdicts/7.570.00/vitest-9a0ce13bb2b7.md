---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > ends a window when its source is set to keep reviews forever
digest: 62e079c1695044328a484e8b85849c663bba9b64ffc75af786f37001cc4c905f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 473714cb2
tree: e77b9b89aadbe35d6c4bed501cc3f7fbc885ffcc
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > ends a window when its source is set to keep reviews forever$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

A stored window whose source is now set to keep reviews forever is sent again as it was, so the window never ends.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -57,7 +57,7 @@
   const rows = windowRows(profiles, windows)
   const { draft, edit, barProps, onFieldBlur } = useDraftEditor({
     initial: (): DraftProfile[] => toDraft(rows),
-    toWire: (next: DraftProfile[]) => windowsOf(toWire(next)),
+    toWire: (next: DraftProfile[]) => [...windowsOf(toWire(next)), ...windows.filter((window) => next.some((row) => row.profile.id === window.id && row.keepForever))], // voc-eval break
     problem: (next: DraftProfile[]) => windowsProblem(next),
     save: (next: RetentionWindow[]) => sourceProfilesApi.saveWindows(next),
     onSaved: (saved) => queryClient.setQueryData(retentionWindowsKey(), saved),
```

## Red

```
     × ends a window when its source is set to keep reviews forever 5166ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > ends a window when its source is set to keep reviews forever
AssertionError: expected [ { windows: [ { …(3) }, { …(3) } ] } ] to strictly equal [ { windows: [ { …(3) } ] } ]
- Expected
+ Received
+       {
+         "id": "workspace_only",
+         "retention_days": 90,
+         "retention_legal_basis": "Workspace terms",
+       },
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:96:69
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > ends a window when its source is set to keep reviews forever 160ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > ends a window when its source is set to keep reviews forever 158ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > ends a window when its source is set to keep reviews forever 161ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Ends a window when its source is set to keep reviews forever.
- **Real path.** The real editor and its draft hook build and send the PUT through sourceProfilesApi.saveWindows; fetchApi is the routed stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a stored window whose source is now set to keep reviews forever is sent again as it was, so the window never ends), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix gave this test file one shared helper (assertions unchanged), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
