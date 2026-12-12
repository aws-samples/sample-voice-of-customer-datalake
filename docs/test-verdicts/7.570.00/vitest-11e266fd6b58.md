---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

Every edit of a row is written at once with PUT /settings/retention-windows, bypassing the Save and its legal-basis check, so a window with no basis is sent.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -62,8 +62,11 @@
     save: (next: RetentionWindow[]) => sourceProfilesApi.saveWindows(next),
     onSaved: (saved) => queryClient.setQueryData(retentionWindowsKey(), saved),
   })
-  const update = (id: string, change: Partial<DraftProfile>) =>
-    edit(draft.map((row) => (row.profile.id === id ? { ...row, ...change } : row)))
+  const update = (id: string, change: Partial<DraftProfile>) => { // voc-eval break
+    const next = draft.map((row) => (row.profile.id === id ? { ...row, ...change } : row))
+    edit(next)
+    void sourceProfilesApi.saveWindows(windowsOf(toWire(next))).catch(() => undefined)
+  }
   return (
     <div className="space-y-3" onBlur={onFieldBlur}>
       {draft.length === 0 && <p className="text-sm text-muted">{t('windowsEmpty')}</p>}
```

## Red

```
     × sends nothing while a window has no legal basis, and says which 167ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which
AssertionError: expected [ { windows: [ { …(3) }, …(2) ] } ] to strictly equal []
- Expected
+ Received
- []
+ [
+   {
+     "windows": [
+       {
+         "id": "sales_csv",
+         "retention_days": 365,
+         "retention_legal_basis": "",
+       },
+       {
+         "id": "support_tickets",
+         "retention_days": 365,
+         "retention_legal_basis": "Support terms",
+       },
+       {
+         "id": "workspace_only",
+         "retention_days": 90,
+         "retention_legal_basis": "Workspace terms",
+       },
+     ],
+   },
+ ]
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:104:49
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which 157ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which 163ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > sends nothing while a window has no legal basis, and says which 160ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Sends nothing while a window has no legal basis, and says which.
- **Real path.** The real editor, RetentionField and the problem check render the message; fetchApi is the routed stand-in that records the PUT.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (every edit of a row is written at once with PUT /settings/retention-windows, bypassing the Save and its legal-basis check, so a window with no basis is sent), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix gave this test file one shared helper (assertions unchanged), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
