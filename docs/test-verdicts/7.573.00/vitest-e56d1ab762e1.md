---
item: 7.573.00
test: voc-datalake/frontend/src/pages/Settings/useAdminLocation.test.tsx::an item closed in place > replaces the address, so Back skips the closed item
digest: 8c107696d446abb14a34f7ef8c80756a35d0f29379a95e4f74806d0d7a4f08b5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's Users item (docs/multi-workspace.md (e4), owed before run --apply is lifted), after the Sources item, with Promote's help text after the move.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/useAdminLocation.test.tsx -t '^an item closed in place > replaces the address, so Back skips the closed item$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

Opening or closing an item ignores the replace option, so a close in place pushes a history entry.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/useAdminLocation.ts b/voc-datalake/frontend/src/pages/Settings/useAdminLocation.ts
--- a/voc-datalake/frontend/src/pages/Settings/useAdminLocation.ts
+++ b/voc-datalake/frontend/src/pages/Settings/useAdminLocation.ts
@@ -74,7 +74,7 @@
   const address = useLocation()
   const move = usePlaceNavigate()
   const open: OpenItem = (item, options) => {
-    move({ pathname: adminPath({ tab, section, item }), search: address.search }, options)
+    move({ pathname: adminPath({ tab, section, item }), search: address.search }) // voc-eval break
   }
   return [adminItemOf(address.pathname, tab, section), open]
 }
```

## Red

```
     × replaces the address, so Back skips the closed item 16ms
 Test Files  1 failed (1)
      Tests  1 failed | 60 skipped (61)
 FAIL  src/pages/Settings/useAdminLocation.test.tsx > an item closed in place > replaces the address, so Back skips the closed item
AssertionError: expected '/admin/access/users/invite' to be '/dashboard' // Object.is equality
Expected: "/dashboard"
Received: "/admin/access/users/invite"
 ❯ src/pages/Settings/useAdminLocation.test.tsx:75:31
```

The failure is the test's own expectation, shown above.

## Green

After `useAdminLocation.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/pages/Settings/useAdminLocation.test.tsx > an item closed in place > replaces the address, so Back skips the closed item 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 60 skipped (61)
```

```
 ✓ src/pages/Settings/useAdminLocation.test.tsx > an item closed in place > replaces the address, so Back skips the closed item 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 60 skipped (61)
```

```
 ✓ src/pages/Settings/useAdminLocation.test.tsx > an item closed in place > replaces the address, so Back skips the closed item 13ms
 Test Files  1 passed (1)
      Tests  1 passed | 60 skipped (61)
```

## Reasons

- **Tests the item.** Replaces the address, so Back skips the closed item.
- **Real path.** The real usePersonInPath, useItemInPath and usePlaceNavigate drive a real memory router (TestRouter); nothing is stubbed on this path.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (opening or closing an item ignores the replace option, so a close in place pushes a history entry), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
