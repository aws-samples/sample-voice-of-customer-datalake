---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stored_row_on_a_date_no_item_counts_drifts_too
digest: 35783b8c492ab264ef9ca2b094e520517266d69f75d36b9566f03b880a99fb1a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: 4e6665101
tree: dea781a20f03d71a6bbe4a5bca865bad5ade2515
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stored_row_on_a_date_no_item_counts_drifts_too
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A stored row on a date no item counts is judged as drift whatever its value, so a row zeroed there still drifts. (Refitted on the carried tree: The uncounted-date check folded into _drift's single comparison over targets and existing keys; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -149,1 +149,1 @@
-        deployment.targets.get(key) or {}))
+        deployment.targets.get(key) or {}) or key not in deployment.targets)  # voc-eval2 break
```

## Red

```
____________ test_a_stored_row_on_a_date_no_item_counts_drifts_too _____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:292: in test_a_stored_row_on_a_date_no_item_counts_drifts_too
    assert 'drift' not in _rebuild(counters, tables)   # a zero is no drift
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'drift' not in {'status': 'ready', 'summary': {'items': 6, 'rows': 53, 'rows_written': 0, 'rows_zeroed': 0, ...}, 'drift': ['daily_category'], 'drift_rows': 1}
E    +  where {'status': 'ready', 'summary': {'items': 6, 'rows': 53, 'rows_written': 0, 'rows_zeroed': 0, ...}, 'drift': ['daily_category'], 'drift_rows': 1} = _rebuild(<module 'migration_counters' from '<scratch>/voc-datalake/scripts/workspaces/migration_counters.py'>, {'feedback': dynamodb.Table(name='mc-feedback'), 'live': dynamodb.Table(name='mc-live-aggregates'), 'rebuilt': dynamodb.Table(name='mc-rebuilt-aggregates')})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stored_row_on_a_date_no_item_counts_drifts_too
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_a_stored_row_on_a_date_no_item_counts_drifts_too
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a stored row on a date no item counts is judged as drift whatever its value, so a row zeroed there still drifts. (Refitted on the carried tree: The uncounted-date check folded into _drift's single comparison over targets and existing keys; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first tuple assert still passes; assert 'drift' not in _rebuild(...) after the ghost row is set to 0 fails: drift ['daily_category'] is noted
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree dea781a2 at 4e6665101 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
