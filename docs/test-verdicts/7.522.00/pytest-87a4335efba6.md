---
item: 7.522.00
test: voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_an_archived_file_beside_a_staged_one_skips_only_the_archived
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_an_archived_file_beside_a_staged_one_skips_only_the_archived
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

only a workspace run skips an archived file; a deployment-wide trigger still imports processed/ files

```diff
diff --git a/voc-datalake/plugins/s3_import/ingestor/handler.py b/voc-datalake/plugins/s3_import/ingestor/handler.py
--- a/voc-datalake/plugins/s3_import/ingestor/handler.py
+++ b/voc-datalake/plugins/s3_import/ingestor/handler.py
@@ -377,7 +377,7 @@
         staged = self._staged_key(key)
         if staged is None:
             return self._refuse_unread_key(key, started_at)
-        if not reprocess and staged.split("/")[0] == PROCESSED_FOLDER:
+        if not reprocess and self.scope is not None and staged.split("/")[0] == PROCESSED_FOLDER:  # voc-eval break
             # The rule: processed/ is never imported from a trigger; a reprocess reads processed/<folder>/<file>.
             # Its rows were imported when the file was staged; importing it again would name them `S3 - processed`,
             # a new source the duplicate check never matches. M3's delta copies these files into default once writes may be open,
```

## Red

```
E   AssertionError: assert [{'file': 're...rocessed': 2}] == [{'file': 're...rocessed': 0}]
E     
E     At index 1 diff: {'file': 'processed/reviews/may.csv', 'items_processed': 2} != {'file': 'processed/reviews/may.csv', 'items_processed': 0}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_an_archived_file_beside_a_staged_one_skips_only_the_archived
============================== 1 failed in 0.41s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/s3_import/ingestor/test_s3_import_reprocess.py::TestATriggerNeverImportsAnArchivedFile::test_an_archived_file_beside_a_staged_one_skips_only_the_archived
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** An archived file beside a staged one skips only the archived.
- **Real path.** The real ingestor handler (plugins/s3_import/ingestor/handler.py) driven with the trigger's own event shape, and the real M3 delta (scripts/workspaces/migrate_copy.py) against moto's buckets and tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (only a workspace run skips an archived file; a deployment-wide trigger still imports processed/ files), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.522.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.522.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.522.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.522.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
