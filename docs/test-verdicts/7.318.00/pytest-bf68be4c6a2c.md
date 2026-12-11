---
item: 7.318.00
test: voc-datalake/lambda/shared/test/test_migration_writes.py::test_only_the_migrations_own_inserts_and_modifies_are_skipped[MODIFY-new1-old1-True]
digest: 155630f38cdc96b02d8d8644ca6a2767e4a20370cf456d879ef0b7511840fac4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

Slice 3h-M2a of the migration into default: the stream consumers skip the migration's own writes. An insert or modify whose new image carries the migration's marker and whose old image does not is the migration's own; an application's whole-item put, an edit leaving the marker as it was and every removal never are. The aggregator, the one stream consumer, skips such a record on its one-record path before the scope's status read (counted, no counter or data version moved) and never lets one join a coalesced run; the dry run's precondition 0 imports the rule from the checkout and runs it on stand-in records.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_writes.py::test_only_the_migrations_own_inserts_and_modifies_are_skipped[MODIFY-new1-old1-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6c53138ce, the carry's HEAD.

## Break

In `migration_writes.py` line 28, one condition changed: `return image.get(MIGRATED_AT) if isinstance(image, Mapping) else None` becomes `return image.get(MIGRATED_AT) if not isinstance(image, Mapping) else None`.

```diff
diff --git a/voc-datalake/lambda/shared/migration_writes.py b/voc-datalake/lambda/shared/migration_writes.py
--- a/voc-datalake/lambda/shared/migration_writes.py
+++ b/voc-datalake/lambda/shared/migration_writes.py
@@ -34,7 +34,7 @@
 
 
 def _marker(image: object) -> object:
-    return image.get(MIGRATED_AT) if isinstance(image, Mapping) else None
+    return image.get(MIGRATED_AT) if not isinstance(image, Mapping) else None
 
 
 def is_migration_write(event_name: object, new_image: object, old_image: object) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_writes.py F               [100%]
voc-datalake/lambda/shared/test/test_migration_writes.py:28: in test_only_the_migrations_own_inserts_and_modifies_are_skipped
E   AssertionError: assert False is True
E    +  where False = is_migration_write('MODIFY', {'migrated_at': {'S': '2026-12-05T01:00:00+00:00'}}, {'migrated_at': {'S': '2026-12-05T00:00:00+00:00'}})
FAILED voc-datalake/lambda/shared/test/test_migration_writes.py::test_only_the_migrations_own_inserts_and_modifies_are_skipped[MODIFY-new1-old1-True]
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_writes.py .               [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_writes.py .               [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_writes.py .               [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the migrations own inserts and modifies are skipped.
- **Real path.** The real rule (`shared/migration_writes.py`), the aggregator (`lambda/aggregator/handler.py`) over moto tables with the dedupe table, and the dry run (`scripts/workspaces/migrate_default.py`) over the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_writes.py` line 28, one condition changed: `return image.get(MIGRATED_AT) if isinstance(image, Mapping) else None` becomes `return image.get(MIGRATED_AT) if not isinstance(image, Mapping) else None`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/230 on voc-lead's carry of voc-mp-d's M2a as 7.318.00 (at 6c53138ce, tree fefada38), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.318.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
