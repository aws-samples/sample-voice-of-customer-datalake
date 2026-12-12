---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id's name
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id'"'"'s name$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

A stored window of a source with no deployment profile gets no row, so the orphan window disappears from the editor.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -34,7 +34,7 @@
  *  without a label (so a problem names it as its heading does); each with its window. */
 function windowRows(profiles: readonly SourceProfile[], windows: readonly RetentionWindow[]): SourceProfile[] {
   const profiled = new Set(profiles.map((profile) => profile.id))
-  const bare = windows.filter((window) => !profiled.has(window.id))
+  const bare = windows.filter((window) => !profiled.has(window.id) && window.id === '') // voc-eval break
     .map((window) => defaultSourceProfile(window.id, sourceLabel(window.id)))
   return withWindows([...profiles, ...bare], windows)
 }
```

## Red

```
     × shows a source of each deployment profile and of each stored window, a window with no profile by its id's name 142ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id's name
TestingLibraryElementError: Unable to find an accessible element with the role "region" and name `/^workspace only$/i`
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:68:19
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id's name 125ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id's name 120ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows a source of each deployment profile and of each stored window, a window with no profile by its id's name 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Shows a source of each deployment profile and of each stored window, a window with no profile by its id's name.
- **Real path.** The real editor, its draft hook and the real api module render; only fetchApi is a routed stand-in at the network edge.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a stored window of a source with no deployment profile gets no row, so the orphan window disappears from the editor), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/248 on voc-lead's train 54 landing fix (at 473714cb2): the fix gave this test file one shared helper (assertions unchanged), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
