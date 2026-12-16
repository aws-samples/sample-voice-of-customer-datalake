---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing[not-recorded]
digest: be7054ecdf5bee6274bf87616644f01c026b755b567f3d5eed6da94e2e92b367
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing[not-recorded]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A recorded copy default still holds is never counted gone, so a carry record whose from the delta never recorded is carried. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -283,1 +283,1 @@
-        gone = min(count, standing[entry]) if count > 0 else 0
+        gone = 0  # voc-eval2 break
```

## Red

```
_ test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing[not-recorded] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:202: in test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing
    assert _rows(check, world).get('reason') == 'last_check_differs'
E   AssertionError: assert None == 'last_check_differs'
E    +  where None = <built-in method get of dict object at 0xf97e841ad2c0>('reason')
E    +    where <built-in method get of dict object at 0xf97e841ad2c0> = {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'}, 'recopied': True}], 'gone_both_sides': {'participants': 1}}.get
E    +      where {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [{'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'}, 'recopied': True}], 'gone_both_sides': {'participants': 1}} = _rows(<module 'migration_last_check' from '<scratch>/voc-datalake/scripts/workspaces/migration_last_check.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf97e85444510>, meta=<function store_fo...3JTCW5WBSH5F4', participants=dynamodb.Table(name='voc-participants'), workspaces=dynamodb.Table(name='voc-workspaces')))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing[not-recorded]
============================== 1 failed in 2.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing[not-recorded]
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a recorded copy default still holds is never counted gone, so a carry record whose from the delta never recorded is carried.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _rows(check, world).get('reason') == 'last_check_differs' fails: ready, carried
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
