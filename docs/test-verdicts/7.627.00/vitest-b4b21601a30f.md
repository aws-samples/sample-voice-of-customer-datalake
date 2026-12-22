---
item: 7.627.00
test: voc-datalake/frontend/src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx::DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up
digest: 30bce1589007086d04eed8a7f6822842622bd6a883c23981ba127180c7066e38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's items: a persona's avatar retries and says when it could not be made, and the document editor opens as the page alone; and 7.626.00's app store gaps closed.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx -t '^DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up$'
```

Every run below is this command, from the repository root of a scratch tree whose `voc-datalake` was made equal to the `sha` above (the three green runs with `--reporter=verbose` added). The author's tree was not edited.

## Break

Each menu's box is positioned at every width, so on a phone a menu hangs from its own button again and covers the bar's second row.

```diff
diff --git a/voc-datalake/frontend/src/components/DocumentCanvas/actions/menuBar.ts b/voc-datalake/frontend/src/components/DocumentCanvas/actions/menuBar.ts
--- a/voc-datalake/frontend/src/components/DocumentCanvas/actions/menuBar.ts
+++ b/voc-datalake/frontend/src/components/DocumentCanvas/actions/menuBar.ts
@@ -23,7 +23,7 @@
 export const MENUBAR_CLASS = 'relative flex flex-wrap items-center gap-0.5'
 
 /** The box around one menu's button and its popup: the popup's anchor from `sm` up (MENUBAR_CLASS's on a phone). */
-export const MENUBAR_MENU_CLASS = 'sm:relative'
+export const MENUBAR_MENU_CLASS = 'relative'
 
 /** A menu of the bar: under its button, aligned to its start (under the whole bar on a phone: MENUBAR_CLASS). */
 export const MENUBAR_POPUP_CLASS = 'menu absolute left-0 top-full z-30 mt-1 w-64 max-w-[calc(100vw-2rem)]'
```

## Red

```
     × opens every menu under the whole bar on a phone, and under its own button from sm up 278ms
 Test Files  1 failed (1)
      Tests  1 failed | 20 skipped (21)
 FAIL  src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx > DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up
AssertionError: expected [ { menu: 'Document', …(3) }, …(5) ] to strictly equal [ { menu: 'Document', …(3) }, …(5) ]
- Expected
+ Received
-     "phone": true,
+     "phone": false,
-     "phone": true,
+     "phone": false,
-     "phone": true,
+     "phone": false,
-     "phone": true,
+     "phone": false,
-     "phone": true,
+     "phone": false,
-     "phone": true,
+     "phone": false,
 ❯ src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx:223:20
```

## Green

After `menuBar.ts` was copied back and compared byte-identical, three runs:

```
 ✓ src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx > DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up 239ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx > DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up 258ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

```
 ✓ src/components/DocumentCanvas/actions/DocumentActionsBar.menubar.test.tsx > DocumentActionsBar: the menu bar > opens every menu under the whole bar on a phone, and under its own button from sm up 249ms
 Test Files  1 passed (1)
      Tests  1 passed | 20 skipped (21)
```

## Reasons

- **Tests the item.** Opens every menu under the whole bar on a phone, and under its own button from sm up.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (each menu's box is positioned at every width, so on a phone a menu hangs from its own button again and covers the bar's second row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.627.00's (voc-mp-g's phone menu fix, option 1; voc-lead 12-22 00:19) at 30e8fe5f7 with 7.627.00's working tree.
