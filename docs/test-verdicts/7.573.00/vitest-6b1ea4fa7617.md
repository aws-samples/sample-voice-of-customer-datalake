---
item: 7.573.00
test: voc-datalake/frontend/src/components/UserAdmin/UserAdmin.moved.test.tsx::Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/UserAdmin/UserAdmin.moved.test.tsx -t '^Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

The page header is always told the deployment has not moved, so Invite person is offered after the move.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx b/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
--- a/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/UserAdmin.tsx
@@ -130,7 +130,7 @@
 
   return (
     <div className="space-y-4">
-      <UsersHeader count={users.length} notice={notice} moved={moved} onInvite={() => open(PEOPLE_INVITE)} />
+      <UsersHeader count={users.length} notice={notice} moved={false} onInvite={() => open(PEOPLE_INVITE)} />
 
       {moved ? <MembersMovedNotice /> : null}
 
```

## Red

```
     × offers no Invite, and an invite link opens no dialog 154ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog
AssertionError: expected [ <button …(2)>…(1)</button>, null ] to strictly equal [ null, null ]
- Expected
+ Received
-   null,
+   <button
+     class="btn btn-primary flex w-full items-center justify-center gap-2 sm:w-auto"
+     type="button"
+   >
+     <svg
+       aria-hidden="true"
+       class="lucide lucide-user-plus"
+       fill="none"
+       height="16"
+       stroke="currentColor"
+       stroke-linecap="round"
+       stroke-linejoin="round"
+       stroke-width="2"
+       viewBox="0 0 24 24"
+       width="16"
+       xmlns="http://www.w3.org/2000/svg"
+     >
+       <path
+         d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"
+       />
+       <circle
+         cx="9"
+         cy="7"
+         r="4"
+       />
+       <line
+         x1="19"
+         x2="19"
+         y1="8"
+         y2="14"
+       />
```

The failure is the test's own expectation, shown above.

## Green

After `UserAdmin.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog 140ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog 144ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Invite, and an invite link opens no dialog 143ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Offers no Invite, and an invite link opens no dialog.
- **Real path.** The real UserAdmin and UsersHeader render with the moved flag set through the real setDeploymentMoved; the API client is a stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the page header is always told the deployment has not moved, so Invite person is offered after the move), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
