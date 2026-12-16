---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
digest: 32d148ab3ce7a9555acd5633d86a9899505632451b9c9a28ecf67440cdb42250
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
```

## Break

In `voc-datalake/lambda/jobs/retention/copies.py`, `if whole_source and not retention.is_deletable_upload(key, named):` became `if whole_source and not retention.is_deletable_upload(key):  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -278,7 +278,7 @@
         whole_source = self._run.get('field') == SOURCE_FIELD and source == self._run.get('source')
         # Default's own whole-source job (7.475.00): its own uploads and its own folder of the source (``ws/{d}/…``).
         named = job_scope(self._run) if whole_source else None
-        if whole_source and not retention.is_deletable_upload(key, named):
+        if whole_source and not retention.is_deletable_upload(key):  # voc-eval3 break
             swept = retention.raw_source_prefix(source)
             if swept is not None and named is not None:
                 swept = retention.migration_copy_key(swept, named)
```

## Red

```
_______ test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed _______
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:194: in test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
    assert _versions(aws, upload) == []
E   AssertionError: assert ['ws/ws_01JC3...1/import.csv'] == []
E     
E     Left contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/csv_upload/2026/01/01/import.csv'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_own_csv_upload_of_the_source_is_deleted_not_listed
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

An import's whole file under default's own ``ws/{d}/raw/csv_upload/``, as the deployment's job deletes its own. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.475.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
