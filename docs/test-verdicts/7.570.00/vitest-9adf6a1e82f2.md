---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

A failed read of the profiles hides the whole windows editor behind the load error, though the windows loaded.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -100,7 +100,7 @@
         <h3 id={titleId} className="text-sm font-semibold tracking-tight text-text-strong">{t('windowsTitle')}</h3>
         <p className="text-sm text-muted">{t('windowsIntro')}</p>
       </div>
-      <DraftLoadGate isLoading={settings.isLoading || windows.isLoading} isError={windows.isError} errorText={t('windowsLoadError')}>
+      <DraftLoadGate isLoading={settings.isLoading || windows.isLoading} isError={windows.isError || settings.isError} errorText={t('windowsLoadError')}>{/* voc-eval break */}
         {/* Remounted when the windows are read again (a save, another admin's), so the draft restarts from them, as
             SourcesManager's editor does; a refetch of the profiles, which only name the rows, keeps the draft. */}
         <WindowsDraft key={windows.dataUpdatedAt}
```

## Red

```
     × shows the windows of sources with no profile when the profiles cannot be read 5021ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read
TestingLibraryElementError: Unable to find role="region" and name `/^workspace only$/i`
 ❯ waitForWrapper node_modules/@testing-library/dom/dist/wait-for.js:163:27
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:169:25
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read 114ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read 111ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows the windows of sources with no profile when the profiles cannot be read 112ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Shows the windows of sources with no profile when the profiles cannot be read.
- **Real path.** The real editor, react-query and DraftLoadGate on a routed GET /settings/sources that throws; fetchApi is the stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a failed read of the profiles hides the whole windows editor behind the load error, though the windows loaded), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix gave this test file one shared helper (assertions unchanged), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
