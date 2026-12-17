---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_another_holders_freeze_check_in_the_hold_group_still_refuses
digest: 724a7a24c240e854e8ab22cdea9c2042e98256e48a0004e673d2f8c20c9dd81e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_another_holders_freeze_check_in_the_hold_group_still_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the hold group's other schedules dropped instead of folded back In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -547,1 +547,1 @@
-    kept += [Schedule(f'{group} ({count} made at run time)', True) for group, count in sorted(others.items())]
+    pass
```

## Red

```
______ test_another_holders_freeze_check_in_the_hold_group_still_refuses _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py:100: in test_another_holders_freeze_check_in_the_hold_group_still_refuses
    assert (passed, 'made at run time' in detail, 'migration-m3-other' in detail) == (False, True, False)
E   assert (True, False, False) == (False, True, False)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_another_holders_freeze_check_in_the_hold_group_still_refuses
============================== 1 failed in 2.08s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_another_holders_freeze_check_in_the_hold_group_still_refuses
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the hold group's other schedules dropped instead of folded back).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (True, False, False) == (False, True, False))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
