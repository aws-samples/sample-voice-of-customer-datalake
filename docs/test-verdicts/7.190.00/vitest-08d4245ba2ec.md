---
item: 7.190.00
test: voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.test.tsx::CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts)
digest: af585ead1836f97bdf6863c8c0e22e23074abeeb49c7e235eb4a9ee040bbab55
verdict: ACCEPT
evaluator: voc-eval/34
author: voc-mp-e/author
sha: a7c576ec6
tree: cd6e21c52674cef65ed45c635a6ec3a9cf4ca9a3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The canvas editor's two drag-handle specs wait for the menus' code to load before their timers start, so a slow full run no longer fails them: the spec file loads the lazily loaded menus module (`CanvasChrome`) while vitest collects it, where no timeout runs. Tests only; no product change.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/Document/edit/editor/CanvasEditor.test.tsx -t '^CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do \(canvasResolve\.ts\)$'
```

Every run below is this command, from the root of a scratch tree whose `voc-datalake/frontend/src` was made equal to
the author's staged tree (cd6e21c5; nothing unstaged), with the same top-level frontend files (only the version in
package.json and its lock differ). The whole file passed 50 there before the breaks. The author's tree was not edited.
The three green runs add `--reporter=verbose` (the same selection; vitest 5 prints the passing test's own line only
with it when not on a terminal). Recorded at a7c576ec6, as the author asked.

## Break

The menus' chrome no longer mounts the block handle (its drag grip).

```diff
diff --git a/voc-datalake/frontend/src/components/Document/edit/editor/CanvasChrome.tsx b/voc-datalake/frontend/src/components/Document/edit/editor/CanvasChrome.tsx
--- a/voc-datalake/frontend/src/components/Document/edit/editor/CanvasChrome.tsx
+++ b/voc-datalake/frontend/src/components/Document/edit/editor/CanvasChrome.tsx
@@ -46,1 +46,1 @@
-      {editable && <BlockHandle editor={editor} onOpenMenu={(pos) => controller.openBlockMenu(pos)} lastPointer={lastPointer} />}
+      {false && <BlockHandle editor={editor} onOpenMenu={(pos) => controller.openBlockMenu(pos)} lastPointer={lastPointer} />}
```

The author proposed another proof, a delay added to CanvasChrome.tsx with the preload removed from the spec. It is
not used as the break: the spec is not product code, and a delay breaks no behaviour. It is checked under Reasons.

## Red

```
     × runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts) 5084ms
 Test Files  1 failed (1)
      Tests  1 failed | 49 skipped (50)
 FAIL  src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts)
Error: expect(received).toHaveAttribute()
Received has type:  Null
Received has value: null
 ❯ src/components/Document/edit/editor/CanvasEditor.test.tsx:69:81
```

No grip is mounted: the test's first expectation, the grip with its label, fails when its wait ends.

## Green

After the product file was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts) 372ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

```
 ✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts) 373ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

```
 ✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > runs the drag handle on the stand-in for Yjs, as the dev server and the build do (canvasResolve.ts) 373ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

## Reasons

- **Tests the item.** The editable canvas mounts the drag handle's grip, with its label, once the menus' code has loaded, and runs on the stand-in for Yjs (no Yjs global; the collaboration modules resolve to the stand-in). With the preload these waits start only once the menus' code is in, which is the
  item.
- **Real path.** The real CanvasEditor, its lazily loaded chrome and the block handle render in the suite's DOM
  (TipTap and ProseMirror real, jsdom's missing layout stubbed to empty boxes).
- **Not a tautology.** The label, the positions and the expected moves are literals; the grip and the moves are read
  from the DOM and its events.
- **Fails on the break.** With the handle not mounted, the grip's expectation fails at line 69.
- **Stable.** Green 3/3 after the restore, and the whole file 50 passed before the breaks.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **The item's own claim, checked in the scratch tree.** With a 12 s delay added to CanvasChrome.tsx's module (after its imports: `await new Promise((resolve) => setTimeout(resolve, 12_000))`), both specs still passed with the preload (2 passed); with the same delay and the preload line removed from the spec, both failed after about 5 s, the grip never mounted (lines 69 and 91). Both files were restored and compared byte-identical after each run. This is evidence for the item, not the recorded break: a spec edit is never a break.
