---
item: 7.318.00
test: voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_the_deltas_rewrite_moves_nothing_and_an_edit_of_a_copy_rebuckets
digest: c0262e1a1baa37ed678bf4776a658ee33b8ddfaf4baf1b9b434846290153dab9
verdict: ACCEPT
evaluator: voc-eval/230
author: voc-mp-d/author
sha: 6c53138ce
tree: 4cfddbb6fe95c68e43dbe9f88bf5ce9aef409c66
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_the_deltas_rewrite_moves_nothing_and_an_edit_of_a_copy_rebuckets
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6c53138ce, the carry's HEAD.

## Break

In `migration_writes.py` line 37, one condition changed: `return marker is not None and marker != _marker(old_image)` becomes `return marker is not None or marker != _marker(old_image)`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_writes.py b/voc-datalake/lambda/shared/migration_writes.py
--- a/voc-datalake/lambda/shared/migration_writes.py
+++ b/voc-datalake/lambda/shared/migration_writes.py
@@ -34,4 +34,4 @@
     if event_name not in _WRITES:
         return False
     marker = _marker(new_image)
-    return marker is not None and marker != _marker(old_image)
+    return marker is not None or marker != _marker(old_image)
```

## Red

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py F   [100%]
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py:80: in test_the_deltas_rewrite_moves_nothing_and_an_edit_of_a_copy_rebuckets
E   assert {'results': [... own write"}]} == {'results': [...: 'success'}]}
E     
E     Differing items:
E     {'results': [{'status': 'skipped', 'reason': "the migration's own write"}]} != {'results': [{'status': 'success'}]}
E     Use -v to get more diff
FAILED voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py::test_the_deltas_rewrite_moves_nothing_and_an_edit_of_a_copy_rebuckets
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `migration_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_migration_writes_skipped.py .   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The deltas rewrite moves nothing and an edit of a copy rebuckets.
- **Real path.** The real rule (`shared/migration_writes.py`), the aggregator (`lambda/aggregator/handler.py`) over moto tables with the dedupe table, and the dry run (`scripts/workspaces/migrate_default.py`) over the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_writes.py` line 37, one condition changed: `return marker is not None and marker != _marker(old_image)` becomes `return marker is not None or marker != _marker(old_image)`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/230 on voc-lead's carry of voc-mp-d's M2a as 7.318.00 (at 6c53138ce, tree fefada38), the first record of this test: the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/230 after the carry's landing fix (at 6c53138ce): the aggregator's moto world with the dedupe table became one helper, `aggregator_fixtures.moto_aggregates_with_dedupe`, which moved the test's digest. Same tests and tables; the Break, Red and Green above are this run's.
