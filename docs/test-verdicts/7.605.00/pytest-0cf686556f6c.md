---
item: 7.605.00
test: voc-datalake/lambda/shared/test/test_operator_scripts_start_clean.py::test_the_operator_folders_hold_the_scripts_the_runbooks_name
digest: eee61cae9fa49afa7b07094c683286a5597b38c3f02891dc6e66ef368650e3d6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3-path
sha: 1eb3c3a3e
tree: 561acd753439072bfb34e921019ef1baab10e6e5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix to M3 (train 62, 7.603.00), before any run --apply: its command line, as the runbook and each script's usage give it, started only with PYTHONPATH=lambda.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_operator_scripts_start_clean.py::test_the_operator_folders_hold_the_scripts_the_runbooks_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of 7.605.00 on train 65, 1eb3c3a3e (tree 561acd75), the gate's own pinned command. The author's tree was not edited.

## Break

migrate_copy.py no longer runs as a script (its guard no longer reads as one), so the discovery misses it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -5619,1 +5619,1 @@
-if __name__ == '__main__':
+if __name__ == '__main__' and False:  # voc-eval2 break
```

## Red

```
_________ test_the_operator_folders_hold_the_scripts_the_runbooks_name _________
<scratch>/voc-datalake/lambda/shared/test/test_operator_scripts_start_clean.py:34: in test_the_operator_folders_hold_the_scripts_the_runbooks_name
    assert {'scripts/workspaces/migrate_cutover.py', 'scripts/workspaces/migrate_copy.py',
E   AssertionError: assert {'scripts/ret...e_cutover.py'} <= {'scripts/ret...ssed.py', ...}
E     
E     Extra items in the left set:
E     'scripts/workspaces/migrate_copy.py'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_operator_scripts_start_clean.py::test_the_operator_folders_hold_the_scripts_the_runbooks_name
============================== 1 failed in 0.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_operator_scripts_start_clean.py::test_the_operator_folders_hold_the_scripts_the_runbooks_name
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.605.00 (M3's command line from a clean checkout)'s rules, the one the break above breaks (migrate_copy.py no longer runs as a script (its guard no longer reads as one), so the discovery misses it).
- **real_path**: it drives the product's own code (migrate_copy.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {'scripts/workspaces/migrate_cutover.py', ...} <= found
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
