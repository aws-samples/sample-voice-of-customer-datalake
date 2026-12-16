---
item: 7.596.00
test: voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_while_the_freeze_row_stands_this_intake_raises_migration_frozen_before_any_other_read
digest: c835bd4a910639b15cc229c16f53ece766db25832b794f06eeb68c7155088231
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 2 (12-14, "Yes, all four"): M1, run again by M3 under its freeze, no longer counts the queue of an email intake that holds its own mail, so that mail no longer makes run…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_while_the_freeze_row_stands_this_intake_raises_migration_frozen_before_any_other_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

the intake never reads the freeze row, so it decides mail while the freeze stands

```diff
diff --git a/voc-datalake/lambda/email_intake/intake.py b/voc-datalake/lambda/email_intake/intake.py
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -471,7 +471,7 @@
         return ctx
     if ctx.workspaces is None:
         raise WorkspacesTableMissing
-    if deployment_frozen(ctx.workspaces):
+    if False and deployment_frozen(ctx.workspaces):  # voc-eval break
         raise MigrationFrozen
     routed = route_marked(ctx.workspaces, frozen=False)
     if routed is None:
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py F    [100%]
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py:59: in test_while_the_freeze_row_stands_this_intake_raises_migration_frozen_before_any_other_read
E   Failed: DID NOT RAISE MigrationFrozen
FAILED voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_while_the_freeze_row_stands_this_intake_raises_migration_frozen_before_any_other_read
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `intake.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** While the freeze row stands this intake raises migration frozen before any other read.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the intake never reads the freeze row, so it decides mail while the freeze stands), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at a58e37060, tree 7f82ff69): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited a module this test reads, which moved its digest. The Break is the earlier verdict's own change; its diff's context lines moved, so it is applied to the one line. The Red and Green above are this run's.
