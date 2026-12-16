---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_without_the_freeze_row_this_run_holds_the_lock_under_the_intake_queue_is_counted[none]
digest: 305b85d496002343dd1736552ab7e6529a9e14f90854c8bd1ea8ba545b585781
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_without_the_freeze_row_this_run_holds_the_lock_under_the_intake_queue_is_counted[none]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 364ebb01c.

## Break

the queue is left out with no M3 freeze row standing

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -913,7 +913,7 @@
         # run's error); no row, a row not M3's, or the lock not this run's, and the queue counts.
         held: dict[str, int | None] = {}
         if (own_lock_holder is not None and intake_holds_its_mail(deployed, prefix)
-                and readers.freeze_holder() is not None and readers.lock_holder() == own_lock_holder):
+                and (readers.freeze_holder() or True) and readers.lock_holder() == own_lock_holder):  # voc-eval break
             readers = replace(readers, queue_depths=held_intake(readers.queue_depths, prefix, held))
         outcome = readers.s0_outcome()
         if outcome.get('status') == s0.ERROR:  # S0 caught its own AWS error: the dry run's too, never a refusal
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:80: in test_without_the_freeze_row_this_run_holds_the_lock_under_the_intake_queue_is_counted
E   assert True is False
FAILED voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_without_the_freeze_row_this_run_holds_the_lock_under_the_intake_queue_is_counted[none]
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Without the freeze row this run holds the lock under the intake queue is counted.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py run_dry_run and freeze_row_holder, loaded as the operator runs it) over injected readers and a fake voc-workspaces table.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the queue is left out with no M3 freeze row standing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 364ebb01c, tree 9b19d861), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
