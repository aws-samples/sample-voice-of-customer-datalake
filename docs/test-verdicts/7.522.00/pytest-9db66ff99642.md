---
item: 7.522.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]
digest: 72eb52a964a877c4b75f99d7854a30fa5e544477f960af1f10cac2e80036f611
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
E   AssertionError: add_metric(name='ImportArchiveSkipped', unit='Count', value=1) call not found
FAILED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]
============================== 1 failed in 0.42s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_a_deployment_trigger_for_an_archived_file_reads_and_imports_nothing[folder]
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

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
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.522.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
