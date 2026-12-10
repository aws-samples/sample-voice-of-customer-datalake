---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
digest: e86a31d6adddda015be14a873151905294bffc7f5d4e502ba1fc416e325af956
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The apply keeps a gone form's copy whenever the deployment's own pins partition of its id holds rows. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3631,1 +3631,3 @@
-        _refuse_pins_kept(store, ws, table, family, copy[copier.MIGRATED_FROM])
+        _refuse_pins_kept(store, ws, table, family, copy[copier.MIGRATED_FROM])
+        if family == 'feedback_forms' and not store.partition_empty(table, pins_pk(str(copy[copier.MIGRATED_FROM].get('sk') or '').removeprefix('FORM#'), workspace=None)):
+            continue
```

## Red

```
_ test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:149: in test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
    _the_form_alone_goes(script, deployment, PIN_FORM)
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:85: in _the_form_alone_goes
    assert (report['status'], report['deleted'], copy in _copies(deployment)) == (
E   AssertionError: assert ('ready', {}, True) == ('ready', {'f...s': 1}, False)
E     
E     At index 1 diff: {} != {'feedback_forms': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
============================== 1 failed in 1.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
============================== 1 passed in 1.19s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.44s ===============================
```

## Reasons

- **tests_item**: pins only in the deployment, never copied, keep no pin form: its copy goes with its tombstone.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
