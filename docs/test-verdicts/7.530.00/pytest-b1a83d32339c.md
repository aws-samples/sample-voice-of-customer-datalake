---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_the_pins_listing_names_each_form_once_from_both_ways
digest: 0c4456f97c0e58324e34e1cce54268882806a35649a7dd58b91009fcc06b75f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

VBF-4 (7.557.00), a trust fix: a workspace's hard delete and its export found a pin form's pins
(`WS#{ws}#PINS#{form}`) only through its `FORM#pf_` row, which the forms page's delete removes while keeping the pins,
so the hard delete left them behind and the export left them out. Both now also walk the projects' prototype rows
(`prototype_row_form`, as the erasure does): the delete lists each form found either way once, before
`feedback_forms` and `projects` go; the export's `prototype_pins` gains a second stage over the live projects'
prototype rows, its carried cursor checked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_the_pins_listing_names_each_form_once_from_both_ways
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The forms found both ways are listed as found, a form named both ways twice. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -857,1 +857,1 @@
-    found = {*forms, *_prototype_forms(ctx)}
+    found = [*forms, *_prototype_forms(ctx)]
```

## Red

```
__________ test_the_pins_listing_names_each_form_once_from_both_ways ___________
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py:93: in test_the_pins_listing_names_each_form_once_from_both_ways
    assert listed == sorted({pins_pk(STORED, workspace=SCOPE), pins_pk(pin_form_id(LEGACY_DOC), workspace=SCOPE)})
E   AssertionError: assert ['WS#ws_01JC3...aaaaaaaaaaaa'] == ['WS#ws_01JC3...aaaaaaaaaaaa']
E     
E     Left contains one more item: 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#PINS#pf_aaaaaaaaaaaaaaaa'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_the_pins_listing_names_each_form_once_from_both_ways
============================== 1 failed in 1.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_the_pins_listing_names_each_form_once_from_both_ways
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the pins' listing names each pin form once, found through the forms partition or a prototype row.
- **real_path**: the workspace hard delete's own sweeps (`lambda/jobs/workspace_delete/sweeps.py`, the pins' listing) on moto, through the job's own steps.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
