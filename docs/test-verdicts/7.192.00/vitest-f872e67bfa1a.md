---
item: 7.192.00
test: voc-datalake/frontend/src/components/Document/DocumentSurface.test.tsx::DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor's chunk arrives
digest: 189d12ca8843791e6fae76a5d4e4e44dd93546b14408c8ab3d431a892babb2ae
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

The comment rail notices a change of the document's text that comes while it is starting to watch it, and three specs that sometimes failed in a full validate now pass every time: the comment layout measures once more as its watch starts, the voice connection clears its end's grace and release timers when the session closes or the host comes back, and the document surface's spec loads the canvas editor's code while vitest collects it.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/Document/DocumentSurface.test.tsx -t '^DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor'"'"'s chunk arrives$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection; vitest 5
prints the passing test's own line only with it when not on a terminal), from the root of a scratch tree whose
`voc-datalake/frontend/src` and `public` were made equal to the carry's staged tree (the `tree` above). The
author's tree was not edited. Recorded at 996355443, the carry's base.

## Break

The canvas editor is loaded eagerly instead of lazily (its module imported at the top, not through `React.lazy`), so the editor is there on the first render. (The fix itself is test-only, a preload of the editor's module in the spec; this break is of the behaviour the test asserts. The other half, the loading fallback set to null, was red too, at the same line's heading query.)

```diff
diff --git a/voc-datalake/frontend/src/components/Document/edit/MarkdownEdit.tsx b/voc-datalake/frontend/src/components/Document/edit/MarkdownEdit.tsx
--- a/voc-datalake/frontend/src/components/Document/edit/MarkdownEdit.tsx
+++ b/voc-datalake/frontend/src/components/Document/edit/MarkdownEdit.tsx
@@ -11,7 +11,7 @@
 import { markdownPolicy } from '../read/markdownPolicy'
 import type { CanvasEditorProps } from './editor/CanvasEditor'
 
-const CanvasEditor = lazy(() => import('./editor/CanvasEditor'))
+const CanvasEditor = (await import('./editor/CanvasEditor')).default
 
 /** The canvas editor's props a field editor takes: no outline, comment selection or focus on mount here. */
 type MarkdownEditProps = Omit<CanvasEditorProps, 'autoFocus' | 'onCommentSelection' | 'onOutlineChange'>
```

## Red

```
     × edits Markdown on the canvas, the text readable until the editor's chunk arrives 129ms
 Test Files  1 failed (1)
      Tests  1 failed | 15 skipped (16)
 FAIL  src/components/Document/DocumentSurface.test.tsx > DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor's chunk arrives
AssertionError: expected [ <h1 id="h-plan"></h1>, …(1) ] to strictly equal [ Anything, null ]
- Expected
+ Received
-   null,
+   <div
+     aria-label="Launch plan"
+     aria-multiline="true"
+     class="tiptap ProseMirror canvas-editor__content"
+     contenteditable="true"
+     role="textbox"
+     tabindex="0"
+     translate="no"
+   >
+     <h1
+       id="h-plan"
+     >
+       Plan
+     </h1>
+     <p>
+       Ship it.
+     </p>
+   </div>,
 ❯ src/components/Document/DocumentSurface.test.tsx:145:92
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/components/Document/DocumentSurface.test.tsx > DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor's chunk arrives 370ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
✓ src/components/Document/DocumentSurface.test.tsx > DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor's chunk arrives 368ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

```
✓ src/components/Document/DocumentSurface.test.tsx > DocumentSurface: edit > edits Markdown on the canvas, the text readable until the editor's chunk arrives 368ms
 Test Files  1 passed (1)
      Tests  1 passed | 15 skipped (16)
```

## Reasons

- **Tests the item.** In edit mode the first render must show the document's Markdown as read (its heading) and no editor yet, then the canvas must become the labelled text box holding it.
- **Real path.** The real DocumentSurface, its MarkdownEdit and the lazily loaded canvas editor in the suite's DOM; only the adapter is a test double.
- **Not a tautology.** The expected texts, names and counts are literals of the test, read from the DOM or the fake
  timers, not values the code under test computed.
- **Fails on the break.** With the editor loaded eagerly, it is there on the first render (line 144).
- **Stable.** Green 3/3 after the restore, and the four files 53 passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/114 on voc-lead's carry of 7.178.00 as 7.213.00 (tree 040719b6, at 996355443; the commit adds a row to DocumentSurface.test.tsx's read-only table, so this test's file and digest moved): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
