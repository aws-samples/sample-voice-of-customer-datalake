---
item: 7.573.00
test: voc-datalake/frontend/src/components/UserAdmin/UserAdmin.moved.test.tsx::Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it
digest: 118a527a8396a579b37910b94c159f14733988026d0190f1aa7ffcdee088ae33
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/UserAdmin/UserAdmin.moved.test.tsx -t '^Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

Closing an invite link after the move pushes a new history entry instead of replacing the address.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx b/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
--- a/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
@@ -71,7 +71,7 @@
   const moved = useDeploymentMoved()
   const inviteAfterTheMove = moved && openItem === PEOPLE_INVITE
   // In place, not a history entry of its own: Back would land on the link again and be closed again.
-  useEffect(() => { if (inviteAfterTheMove) onOpenItem(null, { replace: true }) }, [inviteAfterTheMove, onOpenItem])
+  useEffect(() => { if (inviteAfterTheMove) onOpenItem(null, { replace: false }) }, [inviteAfterTheMove, onOpenItem]) // voc-eval break
   return moved
 }
 
```

## Red

```
     × closes an invite link in place, so the address says nothing is open and Back skips it 5109ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it
AssertionError: expected "vi.fn()" to be called with arguments: [ null, { replace: true } ]
Received:
-     "replace": true,
+     "replace": false,
 ❯ src/components/UserAdmin/UserAdmin.moved.test.tsx:58:44
 ❯ runWithExpensiveErrorDiagnosticsDisabled node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback node_modules/@testing-library/dom/dist/wait-for.js:118:16
```

The failure is the test's own expectation, shown above.

## Green

After `UserAdmin.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it 123ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it 126ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > closes an invite link in place, so the address says nothing is open and Back skips it 121ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Closes an invite link in place, so the address says nothing is open and Back skips it.
- **Real path.** The real useMovedClosesInvite effect in UserAdmin runs; onOpenItem is a vi.fn stand-in for the address hook and the API client is mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (closing an invite link after the move pushes a new history entry instead of replacing the address), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
