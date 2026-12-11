---
item: 7.532.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_deleted_forms_copy_leaves_no_routing_row
digest: 080ca0323279a0efd68cdd4cb1bc7e6aaa922c347f847932d2b7acd3ed666258
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, M3's delta-gone step (7.563.00, landed as 7.532.00; voc-lead's 23:19 (3), kind fix proposed): the pins rule no longer depends
on the copy steps' order (a gone pin form is kept while the deployment still holds its pins, not only default's copy of
them); a judging walk's refused verdict is judged again by the next run once its cause is gone, instead of keeping every
rerun of its freeze stopped; a deleted form's copy leaves no routing row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_deleted_forms_copy_leaves_no_routing_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The delta's apply keeps a gone form's copy, so the forms route that runs after it would route a public submission to it. (This test is green with the fix reverted: as 7.563.00's decision says, it covers an order the steps already had, so it is judged on its own rule.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4034,1 +4034,1 @@
-        if family not in GONE_APPLIED or store.source_exists(table, copy[copier.MIGRATED_FROM]):
+        if family not in GONE_APPLIED or family == 'feedback_forms' or store.source_exists(table, copy[copier.MIGRATED_FROM]):
```

## Red

```
_______________ test_a_deleted_forms_copy_leaves_no_routing_row ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:171: in test_a_deleted_forms_copy_leaves_no_routing_row
    assert (f"WS#{deployment.ws}#FEEDBACK_FORM", gone_form['sk']) not in _copies(deployment)  # the delta's delete
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ('WS#ws_01M9JFJY5H39R9BKFZPSNW8WHW#FEEDBACK_FORM', 'FORM#ff_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb') not in {('WS#ws_01M9JFJY5H39R9BKFZPSNW8WHW#FEEDBACK_FORM', 'FORM#ff_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), ('WS#ws_01M9JFJY5H39R9BKFZPSNW8WHW#FEEDBACK_FORM', 'FORM#ff_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb')}
E    +  where {('WS#ws_01M9JFJY5H39R9BKFZPSNW8WHW#FEEDBACK_FORM', 'FORM#ff_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'), ('WS#ws_01M9JFJY5H39R9BKFZPSNW8WHW#FEEDBACK_FORM', 'FORM#ff_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb')} = _copies(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xfa9e38f8d590>, meta=<function store_fo...oc-projects'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_deleted_forms_copy_leaves_no_routing_row
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_deleted_forms_copy_leaves_no_routing_row
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: a deleted forms copy leaves no routing row.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, its checkpoints, `gone_verdict` and the pins rule) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
