---
item: 7.377.00
test: voc-datalake/lambda/shared/test/test_migration_import_waiting.py::test_a_file_put_again_after_its_import_is_waiting
digest: 57c937366720cfc747a688a1145263362269d895f28683a8b155eee72dbddbe9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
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

3h-M1's last read of quiescence: a file waiting in the import bucket (item 7 of the pre-flip list).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_import_waiting.py::test_a_file_put_again_after_its_import_is_waiting
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

A file put again after its import still reads as taken by that import: every run is read however old, and a run counts whatever the file's last change.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_quiet.py b/voc-datalake/scripts/workspaces/migration_quiet.py
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -771,7 +771,7 @@
     if not watched:
         return 0
     taken = _imports_started(aggregates, bucket, max_pages, since=min(changed for _key, changed in watched))
-    return sum(1 for key, changed in watched if not (key in taken and taken[key] >= changed))
+    return sum(1 for key, changed in watched if not (key in taken))  # voc-eval break
 
 
 def _imports_started(aggregates: Any, bucket: str, max_pages: int, *, since: datetime) -> dict[str, datetime]:
@@ -785,7 +785,7 @@
     still marks a real run, so this reading keeps it (unlike import_runs.py's own reads)."""
     from boto3.dynamodb.conditions import Attr, Key
 
-    reading = {'KeyConditionExpression': Key('pk').eq(IMPORT_RUN_PK) & Key('sk').gte(since.astimezone(UTC).isoformat()),
+    reading = {'KeyConditionExpression': Key('pk').eq(IMPORT_RUN_PK),
                'FilterExpression': Attr('method').eq(S3_IMPORT_METHOD),
                'ProjectionExpression': 'raw_s3_key, started_at, #status, error_count',
                'ExpressionAttributeNames': {'#status': 'status'}}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_import_waiting.py F       [100%]
voc-datalake/lambda/shared/test/test_migration_import_waiting.py:143: in test_a_file_put_again_after_its_import_is_waiting
E   AssertionError: assert 0 == 1
E    +  where 0 = _waiting(<module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>, <shared.test.test_migration_import_waiting._Bucket object at 0xe793231c7770>, dynamodb.Table(name='voc-aggregates'))
E    +    where <shared.test.test_migration_import_waiting._Bucket object at 0xe793231c7770> = _Bucket({'reviews/a.csv': datetime.datetime(2026, 12, 4, 9, 0, tzinfo=datetime.timezone.utc)})
FAILED voc-datalake/lambda/shared/test/test_migration_import_waiting.py::test_a_file_put_again_after_its_import_is_waiting
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `migration_quiet.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_import_waiting.py .       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_import_waiting.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_import_waiting.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A file put again after its import is waiting.
- **Real path.** The real dry-run check (`scripts/workspaces/migration_quiet.py` `import_files_waiting`) over a moto import bucket and import records; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a file put again after its import still reads as taken by that import (every run read, however old, and a run counting whatever the file's last change)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.377.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.377.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (2 hunks). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
