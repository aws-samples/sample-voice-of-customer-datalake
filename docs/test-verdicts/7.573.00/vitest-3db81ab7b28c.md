---
item: 7.573.00
test: voc-datalake/frontend/src/components/UserAdmin/UserAdmin.moved.test.tsx::Users once the deployment has moved into default > shows a person's role without changing it, its reason as its description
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/UserAdmin/UserAdmin.moved.test.tsx -t '^Users once the deployment has moved into default > shows a person'"'"'s role without changing it, its reason as its description$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

The disabled Role select no longer names the moved reason as its description.

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/UserRoleFlags.tsx b/voc-datalake/frontend/src/components/UserAdmin/UserRoleFlags.tsx
--- a/voc-datalake/frontend/src/components/UserAdmin/UserRoleFlags.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/UserRoleFlags.tsx
@@ -49,7 +49,7 @@
       <label htmlFor={selectId} className="sr-only">{t('userAdmin.roleLabel')}</label>
       {moved ? <p id={reasonId} className="text-xs text-muted">{t('userAdmin.changeInMembers')}</p> : null}
       <select id={selectId} value={current} disabled={save.isPending || moved} className="select w-auto"
-        aria-describedby={moved ? reasonId : undefined}
+        aria-describedby={undefined}
         onChange={(event) => {
           const next = event.target.value
           if ((next === 'admins' || next === 'users') && next !== current) save.mutate(next)
```

## Red

```
     × shows a person's role without changing it, its reason as its description 171ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > shows a person's role without changing it, its reason as its description
AssertionError: expected [ true, undefined ] to strictly equal [ true, …(1) ]
- Expected
+ Received
-   "A workspace's admins change it in its Members settings.",
+   undefined,
 ❯ src/components/UserAdmin/UserAdmin.moved.test.tsx:65:96
```

The failure is the test's own expectation, shown above.

## Green

After `UserRoleFlags.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > shows a person's role without changing it, its reason as its description 175ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > shows a person's role without changing it, its reason as its description 166ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > shows a person's role without changing it, its reason as its description 168ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Shows a person's role without changing it, its reason as its description.
- **Real path.** The real UserEditorSheet and RoleSection render inside UserAdmin with the real moved flag; the API client is a stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the disabled Role select no longer names the moved reason as its description), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
