---
item: 7.522.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]
digest: c8586c3481562c5ce38d24928d3f60d4a641defa5282db4a51846a56e44b0656
verdict: ACCEPT
evaluator: voc-eval/248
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

3h-M3: a trigger never imports an archived processed/ file, and M3's delta copies the import bucket's processed/.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

the skip counts under the wrong metric name (ImportArchiveSkip)

```diff
diff --git a/voc-datalake/plugins/s3_import/ingestor/handler.py b/voc-datalake/plugins/s3_import/ingestor/handler.py
--- a/voc-datalake/plugins/s3_import/ingestor/handler.py
+++ b/voc-datalake/plugins/s3_import/ingestor/handler.py
@@ -67,7 +67,7 @@
 # Where an operator archives ingested files by hand (`processed/<folder>/<file>`).
 PROCESSED_FOLDER = "processed"
 # The metric counting an archived file a trigger skipped unread (``process_file``).
-ARCHIVE_SKIPPED = "ImportArchiveSkipped"
+ARCHIVE_SKIPPED = "ImportArchiveSkip"  # voc-eval break
 # The source of a file at the bucket's root, and of every refused file (never derived from a key that was refused).
 DEFAULT_SOURCE = "S3 - Import"
 # The first segment of a workspace's import folder (``ws/{ws}/...``, shared/ws_repo.py ``s3_prefix``).
```

## Red

```
collected 1 item
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py F    [100%]
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py:256: in test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py:239: in _skips_unread
E   AssertionError: add_metric(name='ImportArchiveSkipped', unit='Count', value=1) call not found
FAILED voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py .    [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py .    [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment trigger for an archived file reads and imports nothing.
- **Real path.** The real ingestor handler (plugins/s3_import/ingestor/handler.py) driven with the trigger's own event shape, and the real M3 delta (scripts/workspaces/migrate_copy.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the skip counts under the wrong metric name (ImportArchiveSkip)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.522.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.522.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
