---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_the_runs_own_freeze_check_and_hold_end_are_left_out_under_its_own_freeze_named
digest: b694b0dbc642c6df1d9cda0e0d879cd4be3b65a2b48df4c90ebc7b39ba19ff53
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_the_runs_own_freeze_check_and_hold_end_are_left_out_under_its_own_freeze_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

Own_schedules leaves nothing out In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -660,7 +660,7 @@
     freeze check (put just before its freeze row lands) and its hold's end, for this run's holder and, while this run
     holds the lock, for the M3 freeze row it resumed (migrate_cutover.py ``_standing_freeze`` puts the check for that
     row's own holder). Nothing without ``own_lock_holder`` or when the lock is not this run's."""
-    if own_lock_holder is None or readers.lock_holder() != own_lock_holder:
+    if True:
         return frozenset()
     standing = readers.freeze_holder()
     holders = {own_lock_holder} | ({standing} if standing and standing.startswith(M3_HOLDER_PREFIX) else set())
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py:90: in test_the_runs_own_freeze_check_and_hold_end_are_left_out_under_its_own_freeze_named
E   assert (False, False, False) == (True, True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_the_runs_own_freeze_check_and_hold_end_are_left_out_under_its_own_freeze_named
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py .  [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (own_schedules leaves nothing out).
- **real_path**: it drives the product's own code (migrate_default.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (False, False, False) == (True, True, True))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
