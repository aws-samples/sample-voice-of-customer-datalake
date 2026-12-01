---
item: 7.190.00
test: voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.test.tsx::CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is
digest: c88cff40e62078e2386b8c6ceebcbbb5786da11dc6aa7347996f55d687b4893d
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-e/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/Document/edit/editor/CanvasEditor.test.tsx -t '^CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is$'
```

Every run below is this command, from the root of a scratch tree whose `voc-datalake/frontend/src` was made equal to
the author's staged tree (cd6e21c5; nothing unstaged), with the same top-level frontend files (only the version in
package.json and its lock differ). The whole file passed 50 there before the breaks. The author's tree was not edited.
The three green runs add `--reporter=verbose` (the same selection; vitest 5 prints the passing test's own line only
with it when not on a terminal). Recorded at a7c576ec6, as the author asked.

## Break

The canvas no longer notes the pointer's moves (its `mousemove` listener is not added), so the handle has no last position to show.

```diff
diff --git a/voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.tsx b/voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.tsx
--- a/voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.tsx
+++ b/voc-datalake/frontend/src/components/Document/edit/editor/CanvasEditor.tsx
@@ -135,7 +135,7 @@
     if (!container) return noCleanup
     const move = (event: MouseEvent) => controller.setPointer({ x: event.clientX, y: event.clientY, buttons: event.buttons })
     const leave = () => controller.setPointer(null)
-    container.addEventListener('mousemove', move, { passive: true })
+    void move
     container.addEventListener('mouseleave', leave)
     return () => {
       container.removeEventListener('mousemove', move)
```

## Red

```
     × notes the pointer over the text, so a block handle mounted later shows where the pointer already is 5097ms
 Test Files  1 failed (1)
      Tests  1 failed | 49 skipped (50)
 FAIL  src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is
AssertionError: expected [] to strictly equal [ { x: 30, y: 60 } ]
- Expected
+ Received
- [
-   {
-     "x": 30,
-     "y": 60,
-   },
- ]
+ []
 ❯ src/components/Document/edit/editor/CanvasEditor.test.tsx:93:39
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is 87ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

```
✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is 85ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

```
✓ src/components/Document/edit/editor/CanvasEditor.test.tsx > CanvasEditor > notes the pointer over the text, so a block handle mounted later shows where the pointer already is 90ms
 Test Files  1 passed (1)
      Tests  1 passed | 49 skipped (50)
```

## Reasons

- **Tests the item.** A pointer moves over a read-only canvas (no handle yet), leaves, and comes back; once the canvas turns editable and the handle mounts, the text gets exactly the one move the handle replays, at the pointer's last position (30, 60). With the preload these waits start only once the menus' code is in, which is the
  item.
- **Real path.** The real CanvasEditor, its lazily loaded chrome and the block handle render in the suite's DOM
  (TipTap and ProseMirror real, jsdom's missing layout stubbed to empty boxes).
- **Not a tautology.** The label, the positions and the expected moves are literals; the grip and the moves are read
  from the DOM and its events.
- **Fails on the break.** With the moves not noted, the replay is missing (line 93).
- **Stable.** Green 3/3 after the restore, and the whole file 50 passed before the breaks.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **The item's own claim, checked in the scratch tree.** With a 12 s delay added to CanvasChrome.tsx's module (after its imports: `await new Promise((resolve) => setTimeout(resolve, 12_000))`), both specs still passed with the preload (2 passed); with the same delay and the preload line removed from the spec, both failed after about 5 s, the grip never mounted (lines 69 and 91). Both files were restored and compared byte-identical after each run. This is evidence for the item, not the recorded break: a spec edit is never a break.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
