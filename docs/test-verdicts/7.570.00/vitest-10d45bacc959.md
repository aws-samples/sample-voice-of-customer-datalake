---
item: 7.570.00
test: voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.test.tsx::RetentionWindowsEditor > names an added source's problem as its heading does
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/SourcesManager/RetentionWindowsEditor.test.tsx -t '^RetentionWindowsEditor > names an added source'"'"'s problem as its heading does$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to 25bdf7c73 (the `tree` above), nothing overlaid, recorded at 25bdf7c73.

## Break

An added source's row is labelled by its raw id, so its problem says 'returns_csv: ...' while its heading says 'Returns csv'.

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/RetentionWindowsEditor.tsx
@@ -82,7 +82,7 @@
       {/* A new row keeps reviews forever until its days are set, so adding one never passes the windows' cap. */}
       <AddSourceProfile knownIds={[]} draft={draft} disabled={false}
         copy={{ label: t('addWindowLabel'), hint: t('addWindowHint'), duplicate: t('windowDuplicate') }}
-        onAdd={(id) => edit([...draft, { ...newProfile(id), profile: defaultSourceProfile(id, sourceLabel(id)) }])} />
+        onAdd={(id) => edit([...draft, { ...newProfile(id), profile: defaultSourceProfile(id, id) }])} />{/* voc-eval break */}
       <DraftSaveBar {...barProps} />
     </div>
   )
```

## Red

```
     × names an added source's problem as its heading does 226ms
 Test Files  1 failed (1)
      Tests  1 failed | 11 skipped (12)
 FAIL  src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > names an added source's problem as its heading does
TestingLibraryElementError: Unable to find an element with the text: Returns CSV: give the legal basis of the retention period.. This could be because the text is broken up by multiple elements. In this case, you can provide a function for your text matcher to make your matcher more flexible.
 ❯ Object.getElementError node_modules/@testing-library/dom/dist/config.js:37:19
 ❯ src/components/SourcesManager/RetentionWindowsEditor.test.tsx:146:19
```

The failure is the test's own expectation, shown above.

## Green

After `RetentionWindowsEditor.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > names an added source's problem as its heading does 230ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > names an added source's problem as its heading does 223ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

```
 ✓ src/components/SourcesManager/RetentionWindowsEditor.test.tsx > RetentionWindowsEditor > names an added source's problem as its heading does 228ms
 Test Files  1 passed (1)
      Tests  1 passed | 11 skipped (12)
```

## Reasons

- **Tests the item.** Names an added source's problem as its heading does.
- **Real path.** The real AddSourceProfile, editor and problem check; fetchApi is the routed stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (an added source's row is labelled by its raw id, so its problem says 'returns_csv: ...' while its heading says 'Returns csv'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
