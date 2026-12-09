---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_settle_is_written_only_over_the_record_as_it_was_read
digest: 734b0790de37dc05c64982aef4cdaaf28a46aac466097110b1b8bf0f8c15474e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 07e3d7e4e7f261809d503767955457a370dd4239
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_settle_is_written_only_over_the_record_as_it_was_read
```

## Break

In `voc-datalake/scripts/workspaces/expire_processed.py`, `ConditionExpression='#s = :read AND ' + ('#m = :marker' if marker else 'attribute_not_exists(#m)'),` became `ConditionExpression='(#s = :read OR #s <> :read) AND ' + ('#m = :marker' if marker else 'attribute_not_exists(#m)'),`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -404,7 +404,7 @@
     try:
         workspaces.put_item(
             Item=dict(row),
-            ConditionExpression='#s = :read AND ' + ('#m = :marker' if marker else 'attribute_not_exists(#m)'),
+            ConditionExpression='(#s = :read OR #s <> :read) AND ' + ('#m = :marker' if marker else 'attribute_not_exists(#m)'),
             ExpressionAttributeNames={'#s': 'state', '#m': 'marker'},
             ExpressionAttributeValues={':read': read['state'], **({':marker': marker} if marker else {})})
     except ClientError as error:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_a_settle_is_written_only_over_the_record_as_it_was_read _________
voc-datalake/lambda/shared/test/test_expire_processed.py:651: in test_a_settle_is_written_only_over_the_record_as_it_was_read
    assert (command.settle_record(world.workspaces, settled, read), stored()) == (
E   AssertionError: assert (True, ('not_...n-m4-abc123')) == (False, ('del...on-m4-first'))
E     
E     At index 0 diff: True != False
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_settle_is_written_only_over_the_record_as_it_was_read
========================= 1 failed, 95 passed in 3.20s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.73s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

A write made since the read stands: a walk's delete under the same record, or the marker named since. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
