---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_the_forms_are_applied_and_the_pins_rule_is_named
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_the_forms_are_applied_and_the_pins_rule_is_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A family whose apply is not built is named before the pins. (Refitted at train 38: the line moved with 7.524.00's library delta.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3436,6 +3436,6 @@
-    if any(family.endswith(PINS_KEPT) for family in gone):
-        return {'reason': DELTA_GONE_PINS_KEPT, 'gone': found}
-    if any(family.endswith(CHUNKS_KEPT) for family in gone):
-        return {'reason': DELTA_GONE_CHUNKS_KEPT, 'gone': found}
-    if not_built:
-        return {'reason': DELTA_NOT_BUILT, 'gone': found}
+    if not_built:
+        return {'reason': DELTA_NOT_BUILT, 'gone': found}
+    if any(family.endswith(PINS_KEPT) for family in gone):
+        return {'reason': DELTA_GONE_PINS_KEPT, 'gone': found}
+    if any(family.endswith(CHUNKS_KEPT) for family in gone):
+        return {'reason': DELTA_GONE_CHUNKS_KEPT, 'gone': found}
```

## Red

```
____________ test_the_forms_are_applied_and_the_pins_rule_is_named _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:192: in test_the_forms_are_applied_and_the_pins_rule_is_named
    assert script.gone_verdict({'feedback_forms#pins_kept': 1, 'company_personas': 1})['reason'] == (
E   AssertionError: assert 'delta_not_built' == 'delta_gone_pins_kept'
E     
E     - delta_gone_pins_kept
E     + delta_not_built
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_the_forms_are_applied_and_the_pins_rule_is_named
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_the_forms_are_applied_and_the_pins_rule_is_named
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: the forms are applied (`delete`), the pins rule is named alone, after a kept or unplaced family and before a family whose apply is not built.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
