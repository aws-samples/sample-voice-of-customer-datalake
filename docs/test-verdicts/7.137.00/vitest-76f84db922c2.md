---
item: 7.137.00
test: voc-datalake/frontend/src/pages/FeedbackForms/preview/window/previewWindow.test.ts::the preview window > leaves no timer behind when it is torn down while a resize settles
digest: a137d54680238739cc612742462d6533f64fded254814194bd645f9725879f60
verdict: ACCEPT
evaluator: voc-eval/33
author: voc-mp-e/author
sha: a7c576ec6
tree: 47f026a3d4c18b5d8a21097ec2280738a1d12c35
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix: the form preview window's resize check (a timer that reads the window's size once it has settled) no longer
outlives the page. The page clears it when it is torn down, and before the next resize starts its own, so it never
fires after the page, or a test's environment, is gone.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/FeedbackForms/preview/window/previewWindow.test.ts -t '^the preview window > leaves no timer behind when it is torn down while a resize settles$'
```

Every run below is this command, from the root of a scratch tree whose `voc-datalake/frontend/src` was made equal to
the author's staged tree (47f026a3; nothing unstaged), with the same top-level frontend files (only the version in
package.json and its lock differ). The whole file passed 8 there before the breaks. The author's tree was not edited.
The three green runs add `--reporter=verbose` (the same selection; vitest 5 prints the passing test's own line only
with it when not on a terminal). Recorded at a7c576ec6, as the author asked.

## Break

The page's teardown no longer clears the settle check's timer.

```diff
diff --git a/voc-datalake/frontend/src/pages/FeedbackForms/preview/window/previewWindow.ts b/voc-datalake/frontend/src/pages/FeedbackForms/preview/window/previewWindow.ts
--- a/voc-datalake/frontend/src/pages/FeedbackForms/preview/window/previewWindow.ts
+++ b/voc-datalake/frontend/src/pages/FeedbackForms/preview/window/previewWindow.ts
@@ -288,8 +288,7 @@
   window.addEventListener('resize', onResize)
   window.addEventListener('hashchange', onAddress)
   return () => {
-    window.clearTimeout(settle.timer)
     window.removeEventListener('resize', onResize)
     window.removeEventListener('hashchange', onAddress)
     current.session.close()
```

I also ran the fix's other half on its own, restored before: the clear before the next resize removed
(`window.clearTimeout(settle.timer)` in `resize`). That one stays **green**: the test makes one resize, so there is
no earlier timer to clear. See the follow-up under Reasons.

## Red

```
     × leaves no timer behind when it is torn down while a resize settles
      Tests  1 failed | 7 skipped (8)
 FAIL  src/pages/FeedbackForms/preview/window/previewWindow.test.ts > the preview window > leaves no timer behind when it is torn down while a resize settles
AssertionError: expected 1 to be +0 // Object.is equality
 ❯ src/pages/FeedbackForms/preview/window/previewWindow.test.ts:124:32
```

One timer is left pending after the teardown, at the test's one assertion.

## Green

After `previewWindow.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/FeedbackForms/preview/window/previewWindow.test.ts > the preview window > leaves no timer behind when it is torn down while a resize settles 19ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/FeedbackForms/preview/window/previewWindow.test.ts > the preview window > leaves no timer behind when it is torn down while a resize settles 18ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

```
 ✓ src/pages/FeedbackForms/preview/window/previewWindow.test.ts > the preview window > leaves no timer behind when it is torn down while a resize settles 17ms
 Test Files  1 passed (1)
      Tests  1 passed | 7 skipped (8)
```

## Reasons

- **Tests the item.** The page boots, a new address in the same window resizes it (the settle check starts), and the
  page is torn down before the check runs; no timer may be left. That is the bug: a check firing after the page, or
  a test's environment, is gone.
- **Real path.** The real `bootPreviewWindow` runs in the suite's DOM with its real `hashchange` handler and
  teardown; only the broadcast channel is a fake and the timers are vitest's fake timers, which count what is left.
- **Not a tautology.** The expected count is a literal, 0, read from the fake timers, not from the code under test.
- **Fails on the break.** With the teardown's clear removed, one timer is left (line 124).
- **Stable.** Green 3/3 after the restore, and the whole file 8 passed before the breaks; fake timers, no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Follow-up (not blocking).** The clear before the next resize is not pinned on its own: two resizes within
  `RESIZE_SETTLE_MS`, then a teardown, would leave the first timer behind, the same bug, and this test makes one. A
  case with two address changes before the teardown would pin it.
