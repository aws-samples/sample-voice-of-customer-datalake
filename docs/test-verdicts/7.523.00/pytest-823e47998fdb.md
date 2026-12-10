---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The judging walk never counts a gone pin form's kept pins. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3379,1 +3379,1 @@
-            if family == 'feedback_forms' and _pins_kept(store, ws, table, copy[copier.MIGRATED_FROM]):
+            if False and family == 'feedback_forms' and _pins_kept(store, ws, table, copy[copier.MIGRATED_FROM]):
```

## Red

```
_ test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:132: in test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing
    assert (report['status'], report.get('reason'), report.get('gone')) == (
E   AssertionError: assert ('refused', '...s_kept', None) == ('refused', '...ins_kept': 1})
E     
E     At index 2 diff: None != {'circuits': 1, 'feedback_forms#pins_kept': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing
============================== 1 failed in 0.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_whose_pins_copy_holds_rows_stops_m3_by_name_and_deletes_nothing
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **tests_item**: a gone pin form whose pins' copy holds a row stops M3 by name, `delta_gone_pins_kept`, counted beside the breaker, deleting nothing, no tombstone, no form id in the report.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
