---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

In the apply, a form is taken for a pin form by its sort key's prefix alone, not the hard delete's id rule, and its copy kept while pins of its name are in default. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3730,1 +3730,3 @@
-        _refuse_pins_kept(store, ws, table, family, copy[copier.MIGRATED_FROM])
+        _refuse_pins_kept(store, ws, table, family, copy[copier.MIGRATED_FROM])
+        if family == 'feedback_forms' and str(copy[copier.MIGRATED_FROM].get('sk') or '').startswith(PIN_FORM_SK_PREFIX) and not store.partition_empty(table, pins_pk(str(copy[copier.MIGRATED_FROM].get('sk') or '').removeprefix('FORM#'), workspace=WorkspaceScope(ws))):
+            continue
```

## Red

```
_______ test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:213: in test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form
    _the_form_alone_goes(script, deployment, lookalike)
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:86: in _the_form_alone_goes
    assert (report['status'], report['deleted'], copy in _copies(deployment)) == (
E   AssertionError: assert ('ready', {}, True) == ('ready', {'f...s': 1}, False)
E     
E     At index 1 diff: {} != {'feedback_forms': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form
============================== 1 failed in 1.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_id_that_only_looks_like_a_pin_forms_is_a_plain_form
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

## Reasons

- **tests_item**: a form id that only looks like a pin form's, with pins of the same name, is deleted as a plain form.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
