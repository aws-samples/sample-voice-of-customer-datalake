---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
digest: 1e3df4d48e8c0b8ad059e283b15bf441604d2f5877959ac53280256bfdfd7dbd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The delta-pass guard is dropped, so the rows part runs outside a delta pass. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_rollback_compare.py
+++ b/voc-datalake/scripts/workspaces/migration_rollback_compare.py
@@ -304,1 +304,1 @@
-    if not store.delta:
+    if False and not store.delta:  # voc-eval2 break
```

## Red

```
__________________ test_outside_a_delta_pass_the_rows_refuse ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py:229: in test_outside_a_delta_pass_the_rows_refuse
    assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {
E   AssertionError: assert {'status': 'r...compared': 1}} == {'status': 'r... 'delta_only'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'tables_compared': 1}}
E     Right contains 1 more item:
E     {'reason': 'delta_only'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_rollback_rows.py::test_outside_a_delta_pass_the_rows_refuse
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.98s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the delta-pass guard is dropped, so the rows part runs outside a delta pass.).
- **real_path**: it drives the product's own code (migration_rollback_compare.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert rollback.rollback_rows(store, world.ws, lambda: True, at=AT, steps=STEPS) == {'status': 'refused', 'reason': 'delta_only'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
