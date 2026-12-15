---
item: 7.318.00
test: voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_a_copy_under_defaults_keys_is_skipped_before_any_status_read
digest: 1af3f2615bce75b1b0bb463a7727043530fedc8bdc4fc9ac0b43bf1089974776
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2a of the migration into default: the stream consumers skip the migration's own writes. An insert or modify whose new image carries the migration's marker and whose old image does not is the migration's own; an application's whole-item put, an edit leaving the marker as it was and every removal never are. The aggregator, the one stream consumer, skips such a record on its one-record path before the scope's status read (counted, no counter or data version moved) and never lets one join a coalesced run; the dry run's precondition 0 imports the rule from the checkout and runs it on stand-in records.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_a_copy_under_defaults_keys_is_skipped_before_any_status_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6c53138ce, the carry's HEAD.

## Break

In `handler.py` line 3104, one condition changed: `if not isinstance(raw, Mapping) or _is_migration_record(raw):  # the migration's own write` becomes `if not isinstance(raw, Mapping) and _is_migration_record(raw):  # the migration's own writ`.

```diff
diff --git a/voc-datalake/lambda/aggregator/handler.py b/voc-datalake/lambda/aggregator/handler.py
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -3117,7 +3117,7 @@
     records with a workspace's, nor two workspaces' (see "Two paths"). None for a record handled alone (a `WS#` key
     naming no workspace too, and a record of a workspace that is not active or whose status cannot be read:
     `record_handler` skips the first two and fails the third, so none joins a run's transaction)."""
-    if not isinstance(raw, Mapping) or _is_migration_record(raw):  # the migration's own write: handled alone, skipped
+    if not isinstance(raw, Mapping) and _is_migration_record(raw):  # the migration's own write: handled alone, skipped
         return None
     refused, scope = record_scope(raw)
     name = raw.get('eventName')
```

## Red

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py F   [100%]
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py:65: in test_a_copy_under_defaults_keys_is_skipped_before_any_status_read
voc-datalake/lambda/aggregator/test/test_workspace_records.py:67: in _apply
voc-datalake/lambda/aggregator/handler.py:3149: in process
voc-datalake/lambda/aggregator/handler.py:3128: in _run_kind
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1176: in __call__
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1180: in _mock_call
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
E   AssertionError: the status was read
FAILED voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_a_copy_under_defaults_keys_is_skipped_before_any_status_read
========================= 1 failed, 1 warning in 0.63s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A copy under defaults keys is skipped before any status read.
- **Real path.** The real rule (`shared/migration_writes.py`), the aggregator (`lambda/aggregator/handler.py`) over moto tables with the dedupe table, and the dry run (`scripts/workspaces/migrate_default.py`) over the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `handler.py` line 3104, one condition changed: `if not isinstance(raw, Mapping) or _is_migration_record(raw):  # the migration's own write` becomes `if not isinstance(raw, Mapping) and _is_migration_record(raw):  # the migration's own writ`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/230 on voc-lead's carry of voc-mp-d's M2a as 7.318.00 (at 6c53138ce, tree fefada38), the first record of this test: the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/230 after the carry's landing fix (at 6c53138ce): the aggregator's moto world with the dedupe table became one helper, `aggregator_fixtures.moto_aggregates_with_dedupe`, which moved the test's digest. Same tests and tables; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.318.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
