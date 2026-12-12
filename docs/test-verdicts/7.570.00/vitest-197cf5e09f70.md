---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > refuses more windows than the platform takes, and says so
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > refuses more windows than the platform takes, and says so$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

Leaving any field writes the draft's windows at once, skipping the windows' cap (and every other check), so more than 50 windows reach the platform.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -65,7 +65,7 @@
   const update = (id: string, change: Partial<DraftProfile>) =>
     edit(draft.map((row) => (row.profile.id === id ? { ...row, ...change } : row)))
   return (
-    <div className="space-y-3" onBlur={onFieldBlur}>
+    <div className="space-y-3" onBlur={(event) => { onFieldBlur(event); void sourceProfilesApi.saveWindows(windowsOf(toWire(draft))).catch(() => undefined) }}>{/* voc-eval break */}
       {draft.length === 0 && <p className="text-sm text-muted">{t('windowsEmpty')}</p>}
       {draft.map((row) => {
         const name = sourceLabel(row.profile.id, rows)
```

## Red

```
     × refuses more windows than the platform takes, and says so 525ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > refuses more windows than the platform takes, and says so
AssertionError: expected [ 'P', …(1) ] to strictly equal [ 'P', [] ]
- Expected
+ Received
-   [],
+   [
+     {
+       "windows": [
+         {
+           "id": "sales_csv",
+           "retention_days": 365,
+           "retention_legal_basis": "",
+         },
+         {
+           "id": "source_0",
+           "retention_days": 90,
+           "retention_legal_basis": "Terms",
+         },
+         {
+           "id": "source_1",
+           "retention_days": 90,
+           "retention_legal_basis": "Terms",
+         },
+         {
+           "id": "source_2",
+           "retention_days": 90,
+           "retention_legal_basis": "Terms",
+         },
+         {
+           "id": "source_3",
+           "retention_days": 90,
+           "retention_legal_basis": "Terms",
+         },
+         {
+           "id": "source_4",
+           "retention_days": 90,
```

The failure is the test's own expectation, shown above.

## Green

After `RetentionWindowsEditor.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > refuses more windows than the platform takes, and says so 594ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > refuses more windows than the platform takes, and says so 514ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > refuses more windows than the platform takes, and says so 498ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Refuses more windows than the platform takes, and says so.
- **Real path.** The real editor, its cap check and DraftSaveBar render the refusal; fetchApi is the routed stand-in that records the PUT.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (leaving any field writes the draft's windows at once, skipping the windows' cap (and every other check), so more than 50 windows reach the platform), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
