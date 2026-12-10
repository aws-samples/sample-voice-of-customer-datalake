---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_test_response_deleted_alone_takes_only_its_own_copy
digest: 4b2ec134d4ba0081450ed543cba0abb2d586c28f125aa44c7975630be06cfc07
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta for `feedback_forms` (7.551.00, voc-lead's 09:36 12-09 (2)): each gone copy of a form's rows
(its `FORM#` row, revisions, funnel counters, saved reports, a test response) is deleted with its contentless
tombstone, as a conversation's; a gone pin form whose pins' copy in default (`WS#{d}#PINS#{form}`) holds a row stops
M3 by name (`delta_gone_pins_kept`), judged before any delete and checked again before its copy's delete in the
apply; only a pin form's id (the hard delete's own rule) is a pin form.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_test_response_deleted_alone_takes_only_its_own_copy
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The apply deletes every copy of the forms, gone or not. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3727,3 +3727,3 @@
-        if family not in GONE_APPLIED or store.source_exists(table, copy[copier.MIGRATED_FROM]):
-            continue
-        held()
+        if family not in GONE_APPLIED or (family != 'feedback_forms' and store.source_exists(table, copy[copier.MIGRATED_FROM])):
+            continue
+        held()
```

## Red

```
__________ test_a_test_response_deleted_alone_takes_only_its_own_copy __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:118: in test_a_test_response_deleted_alone_takes_only_its_own_copy
    assert (report['status'], report['deleted']) == ('ready', {'feedback_forms': 1})
E   AssertionError: assert ('ready', {'f...ck_forms': 6}) == ('ready', {'f...ck_forms': 1})
E     
E     At index 1 diff: {'feedback_forms': 6} != {'feedback_forms': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_test_response_deleted_alone_takes_only_its_own_copy
============================== 1 failed in 1.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_test_response_deleted_alone_takes_only_its_own_copy
============================== 1 passed in 1.96s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **tests_item**: a test response deleted alone takes only its own copy; the form's and the other response's stay.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
