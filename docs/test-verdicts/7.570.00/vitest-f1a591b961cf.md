---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > shows each source's window from the platform row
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > shows each source'"'"'s window from the platform row$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

A window of a source with no profile is shown one day longer than the platform row holds (91 instead of 90).

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -36,7 +36,7 @@
   const profiled = new Set(profiles.map((profile) => profile.id))
   const bare = windows.filter((window) => !profiled.has(window.id))
     .map((window) => defaultSourceProfile(window.id, sourceLabel(window.id)))
-  return withWindows([...profiles, ...bare], windows)
+  return withWindows([...profiles, ...bare], windows.map((window) => (profiled.has(window.id) ? window : { ...window, retention_days: window.retention_days + 1 }))) // voc-eval break
 }
 
 /** What stops a Save: more windows than the platform takes (rows kept forever send none, so only the others count),
```

## Red

```
     × shows each source's window from the platform row 132ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows each source's window from the platform row
Error: expect(element).toHaveValue(90)
Expected the element to have value:
Received:
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:63:79
```

The failure is the test's own expectation, shown above.

## Green

After `RetentionWindowsEditor.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows each source's window from the platform row 125ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows each source's window from the platform row 123ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > shows each source's window from the platform row 122ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Shows each source's window from the platform row.
- **Real path.** The real editor parses the routed GET /settings/retention-windows answer and builds its rows; fetchApi is the only stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (a window of a source with no profile is shown one day longer than the platform row holds (91 instead of 90)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
