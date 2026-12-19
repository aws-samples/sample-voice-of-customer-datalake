---
item: 7.318.00
test: voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_copied_inserts_never_join_a_coalesced_run_and_the_applications_still_count
digest: 7be8dcf9e2a12dba34758fafc37c5235b153270ee8bab3b487f4e8ccd368206d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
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

Slice 3h-M2a of the migration into default: the stream consumers skip the migration's own writes. An insert or modify whose new image carries the migration's marker and whose old image does not is the migration's own; an application's whole-item put, an edit leaving the marker as it was and every removal never are. The aggregator, the one stream consumer, skips such a record on its one-record path before the scope's status read (counted, no counter or data version moved) and never lets one join a coalesced run; the dry run's precondition 0 imports the rule from the checkout and runs it on stand-in records.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_copied_inserts_never_join_a_coalesced_run_and_the_applications_still_count
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6c53138ce, the carry's HEAD.

## Break

In `handler.py` line 3104, one condition changed: `if not isinstance(raw, Mapping) or _is_migration_record(raw):  # the migration's own write` becomes `if not isinstance(raw, Mapping) and _is_migration_record(raw):  # the migration's own writ`.

```diff
diff --git a/voc-datalake/lambda/aggregator/handler.py b/voc-datalake/lambda/aggregator/handler.py
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -3123,7 +3123,7 @@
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
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py:49: in test_copied_inserts_never_join_a_coalesced_run_and_the_applications_still_count
E   AssertionError: assert 0 == 2
E    +  where 0 = <built-in method count of list object at 0xf3774b9308c0>('AggregatorMigrationWritesSkipped')
E    +    where <built-in method count of list object at 0xf3774b9308c0> = ['AggregatesUpdated', 'AggregatesUpdated', 'AggregatesUpdated', 'AggregatesUpdated'].count
E    +    and   'AggregatorMigrationWritesSkipped' = handler.MIGRATION_WRITE_METRIC
FAILED voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_copied_inserts_never_join_a_coalesced_run_and_the_applications_still_count
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

- **Tests the item.** Copied inserts never join a coalesced run and the applications still count.
- **Real path.** The real rule (`shared/migration_writes.py`), the aggregator (`lambda/aggregator/handler.py`) over moto tables with the dedupe table, and the dry run (`scripts/workspaces/migrate_default.py`) over the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `handler.py` line 3104, one condition changed: `if not isinstance(raw, Mapping) or _is_migration_record(raw):  # the migration's own write` becomes `if not isinstance(raw, Mapping) and _is_migration_record(raw):  # the migration's own writ`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/230 on voc-lead's carry of voc-mp-d's M2a as 7.318.00 (at 6c53138ce, tree fefada38), the first record of this test: the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/230 after the carry's landing fix (at 6c53138ce): the aggregator's moto world with the dedupe table became one helper, `aggregator_fixtures.moto_aggregates_with_dedupe`, which moved the test's digest. Same tests and tables; the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.318.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
