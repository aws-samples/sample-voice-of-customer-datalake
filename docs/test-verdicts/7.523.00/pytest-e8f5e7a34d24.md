---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone pin form's copy goes with no tombstone. (Refitted at train 38: the line moved with 7.524.00's library delta.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3762,1 +3762,1 @@
-    tombstone = None if expired else gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key,
+    tombstone = None if expired or str(copy.get('sk') or '').startswith(PIN_FORM_SK_PREFIX) else gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key,
```

## Red

```
_____ test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:147: in test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
    _the_form_alone_goes(script, deployment, PIN_FORM)
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:88: in _the_form_alone_goes
    assert len(_tombstones(deployment)) == 1
E   AssertionError: assert 0 == 1
E    +  where 0 = len({})
E    +    where {} = _tombstones(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe37f617c9a60>, meta=<function store_fo...oc-projects'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
============================== 1 failed in 1.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.05s ===============================
```

## Reasons

- **tests_item**: a gone pin form with no pins in default goes, with one tombstone.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ce31f891 at b00a9ee68 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
