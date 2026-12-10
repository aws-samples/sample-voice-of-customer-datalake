---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row
digest: 864d82784a5d66ae0f1366288943c70925ff801d1a5ec3755f478304ae65de79
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The fix reverted: the export ends after the forms partition's pin forms, with no prototypes' stage. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -472,2 +472,1 @@
-                return Page([], {'stage': PINS_FROM_PROTOTYPES, 'walk': {}, 'forms': [], 'form': None,
-                                 'start': None})
+                return Page([], None)
```

## Red

```
_ test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:334: in test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row
    assert exported == {PIN_FORMS[0]: ['pin_1', 'pin_2', 'pin_3'], PIN_FORMS[2]: ['pin_4'],
E   AssertionError: assert {'pf_00000000...2': ['pin_4']} == {'pf_00000000...5': ['pin_7']}
E     
E     Omitting 2 identical items, use -vv to show
E     Right contains 2 more items:
E     {'pf_00000000000000c3': ['pin_5', 'pin_6'], 'pf_70cfe68e933ec645': ['pin_7']}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_the_pins_of_a_form_the_forms_page_deleted_are_exported_through_its_prototype_row
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

## Reasons

- **tests_item**: the pins of a form the forms page deleted are in the export, found through its prototype row.
- **real_path**: the workspace export's own `prototype_pins` source (`lambda/jobs/workspace_export/entities.py`) and its handler, on moto, across invocations as the job runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
