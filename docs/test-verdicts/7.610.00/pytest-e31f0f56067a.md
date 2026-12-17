---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the resumed freeze row's holder not counted as the run's own In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -666,1 +666,1 @@
-    holders = {own_lock_holder} | ({standing} if standing and standing.startswith(M3_HOLDER_PREFIX) else set())
+    holders = {own_lock_holder}
```

## Red

```
_ test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py:123: in test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not
    assert (held[0], not_held[0]) == (True, False)
E   assert (False, False) == (True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not
============================== 1 failed in 2.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_own_schedules.py::test_a_resumed_freezes_check_is_left_out_while_this_run_holds_the_lock_and_refuses_when_it_does_not
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.09s ===============================
```

```
============================== 1 passed in 2.10s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the resumed freeze row's holder not counted as the run's own).
- **real_path**: it drives the product's own code (migrate_default.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (False, False) == (True, False))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
