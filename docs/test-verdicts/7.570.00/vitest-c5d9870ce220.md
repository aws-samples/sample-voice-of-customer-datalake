---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > adds a window for a source with neither a profile nor a window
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > adds a window for a source with neither a profile nor a window$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

An added source's window starts at 366 days instead of the 365-day default, so the saved window has the wrong days.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -82,7 +82,7 @@
       {/* A new row keeps reviews forever until its days are set, so adding one never passes the windows' cap. */}
       <AddSourceProfile knownIds={[]} draft={draft} disabled={false}
         copy={{ label: t('addWindowLabel'), hint: t('addWindowHint'), duplicate: t('windowDuplicate') }}
-        onAdd={(id) => edit([...draft, { ...newProfile(id), profile: defaultSourceProfile(id, sourceLabel(id)) }])} />
+        onAdd={(id) => edit([...draft, { ...newProfile(id), retentionText: '366', profile: defaultSourceProfile(id, sourceLabel(id)) }])} />{/* voc-eval break */}
       <DraftSaveBar {...barProps} />
     </div>
   )
```

## Red

```
     × adds a window for a source with neither a profile nor a window 273ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > adds a window for a source with neither a profile nor a window
AssertionError: expected { windows: [ { …(3) }, …(2) ] } to strictly equal { windows: [ { …(3) }, …(2) ] }
- Expected
+ Received
-       "retention_days": 365,
+       "retention_days": 366,
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:112:52
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > adds a window for a source with neither a profile nor a window 270ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > adds a window for a source with neither a profile nor a window 272ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > adds a window for a source with neither a profile nor a window 280ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Adds a window for a source with neither a profile nor a window.
- **Real path.** The real AddSourceProfile, editor and draft hook add the row and send the PUT; fetchApi is the routed stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an added source's window starts at 366 days instead of the 365-day default, so the saved window has the wrong days), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix gave this test file one shared helper (assertions unchanged), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
