---
item: 7.573.00
test: voc-datalake/frontend/src/components/UserAdmin/UserAdmin.moved.test.tsx::Users once the deployment has moved into default > offers no Change access, saying where access is set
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
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/components/UserAdmin/UserAdmin.moved.test.tsx -t '^Users once the deployment has moved into default > offers no Change access, saying where access is set$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added), from `voc-datalake/frontend` of a scratch tree whose `voc-datalake` was made equal to b9d92a780 (the `tree` above), nothing overlaid, recorded at b9d92a780.

## Break

After the move the access section no longer says that access is set in the workspace's Members (it shows the Change access label as plain text).

```diff
diff --git a/voc-datalake/frontend/src/components/UserAdmin/UserAccessSection.tsx b/voc-datalake/frontend/src/components/UserAdmin/UserAccessSection.tsx
--- a/voc-datalake/frontend/src/components/UserAdmin/UserAccessSection.tsx
+++ b/voc-datalake/frontend/src/components/UserAdmin/UserAccessSection.tsx
@@ -35,7 +35,7 @@
   return (
     <SheetSection title={t('userAdmin.editor.sections.access')}>
       <StoredAccess username={user.username} />
-      {moved ? <p className="text-xs text-muted">{t('userAdmin.changeInMembers')}</p> : (
+      {moved ? <p className="text-xs text-muted">{t('userAdmin.editor.changeAccess')}</p> : (
         <>
           <button type="button" className="btn btn-secondary btn-sm" onClick={() => { report?.edited(); setOpen(true) }}>
             <ShieldCheck size={14} aria-hidden="true" /> {t('userAdmin.editor.changeAccess')}
```

## Red

```
     × offers no Change access, saying where access is set 182ms
 Test Files  1 failed (1)
      Tests  1 failed | 5 skipped (6)
 FAIL  src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Change access, saying where access is set
AssertionError: expected [ null, 1 ] to strictly equal [ null, 2 ]
- Expected
+ Received
-   2,
+   1,
 ❯ src/components/UserAdmin/UserAdmin.moved.test.tsx:70:105
```

The failure is the test's own expectation, shown above.

## Green

After `UserAccessSection.tsx` was copied back and compared byte-identical to the staged file:

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Change access, saying where access is set 174ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Change access, saying where access is set 176ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

```
 ✓ src/components/UserAdmin/UserAdmin.moved.test.tsx > Users once the deployment has moved into default > offers no Change access, saying where access is set 173ms
 Test Files  1 passed (1)
      Tests  1 passed | 5 skipped (6)
```

## Reasons

- **Tests the item.** Offers no Change access, saying where access is set.
- **Real path.** The real UserAccessSection inside the real editor sheet renders with the real moved flag; the API client (users, category access grant) is a stand-in.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (after the move the access section no longer says that access is set in the workspace's Members (it shows the Change access label as plain text)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
