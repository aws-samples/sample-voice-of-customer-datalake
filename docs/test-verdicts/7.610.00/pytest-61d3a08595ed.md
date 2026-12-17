---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

every group read by name, the reactions group's own-named schedule left out In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -511,1 +511,1 @@
-            if any(shown.startswith(group) for group in named_groups):
+            if True:
```

## Red

```
__ test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze __
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py:111: in test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
    assert (passed, 'EngineeringReactionsGroup (1 made at run time)' in detail) == (False, True)
E   assert (True, False) == (False, True)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
============================== 1 failed in 2.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_schedule_of_any_other_group_still_refuses_under_the_runs_own_freeze
============================== 1 passed in 2.12s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (every group read by name, the reactions group's own-named schedule left out).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (True, False) == (False, True))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
