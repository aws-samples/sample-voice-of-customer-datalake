---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete
digest: 169337595d1679bbb816abd6fcf29eeacae5cca86a6eb5d46815b555c8eb8541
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

VBF-4 (7.557.00), a trust fix: a workspace's hard delete and its export found a pin form's pins
(`WS#{ws}#PINS#{form}`) only through its `FORM#pf_` row, which the forms page's delete removes while keeping the pins,
so the hard delete left them behind and the export left them out. Both now also walk the projects' prototype rows
(`prototype_row_form`, as the erasure does): the delete lists each form found either way once, before
`feedback_forms` and `projects` go; the export's `prototype_pins` gains a second stage over the live projects'
prototype rows, its carried cursor checked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The fix reverted: the pins' listing reads the forms partition alone. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -832,1 +832,1 @@
-    found = {*forms, *_prototype_forms(ctx)}
+    found = set(forms)
```

## Red

```
_ test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete _
<scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py:71: in test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete
    assert {name: _there(world, key) for name, key in pins.items()} == {
E   AssertionError: assert {'stored': Tr...oyment': True} == {'stored': Fa...oyment': True}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'legacy': True} != {'legacy': False}
E     {'stored': True} != {'stored': False}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete
============================== 1 failed in 2.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_delete/test/test_pin_forms_found.py::test_a_pin_form_deleted_from_the_forms_page_leaves_no_pins_after_the_hard_delete
============================== 1 passed in 2.48s ===============================
```

```
============================== 1 passed in 2.51s ===============================
```

```
============================== 1 passed in 2.77s ===============================
```

## Reasons

- **tests_item**: a pin form deleted from the forms page leaves no pins after the workspace's hard delete.
- **real_path**: the workspace hard delete's own sweeps (`lambda/jobs/workspace_delete/sweeps.py`, the pins' listing) on moto, through the job's own steps.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
