---
item: 7.530.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export[forms-entry]
digest: 1cfc046fa8d26b9a2ad472c315b79cc501238ee987c41dc92b9af3b99d1a9eff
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export[forms-entry]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A carried prototypes' stage's forms are not checked. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -328,1 +328,0 @@
-    checked_ids(cursor.get('forms'), is_pin_form_id, 'the pins cursor\'s forms')
```

## Red

```
_ test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export[forms-entry] _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py:332: in test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export
    assert handler.handle_event({**queue(world), 'run': run}, Budget())['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export[forms-entry]
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_handler.py::test_a_carried_prototypes_stage_naming_no_pin_form_fails_the_export[forms-entry]
============================== 1 passed in 0.30s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

## Reasons

- **tests_item**: a carried prototypes' stage naming something that is no pin form fails the export before it reaches a key.
- **real_path**: the workspace export's own `prototype_pins` source (`lambda/jobs/workspace_export/entities.py`) and its handler, on moto, across invocations as the job runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
