---
item: 7.181.00
test: voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
digest: 9335851675d45edf632ea8f364818c74cf27327042e893d869c6829f31ab8ff2
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-b/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

A follow-up to 7.154.00: every key an item links goes through the one rule (`_one_upload`): a whole-source erasure deletes only the deployment's own CSV / JSON uploads (`retention.is_deletable_upload`), lists every other key it keeps, and leaves a key under the erased source's own folder to the source's sweep, so it is no longer listed as kept. What is deleted does not change; that one listing does.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (f8540c3c, voc-mp-n; nothing unstaged), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) 7.154.00's branch put back in `ItemDeleter._whole_upload`: a linked key that is no upload file of the item's own scope is listed for review without going through `_one_upload`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
index e63878b87..b3624c732 100644
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -277,8 +277,7 @@ class ItemDeleter:
             swept = retention.raw_source_prefix(source)
             if swept is not None and named is not None:
                 swept = retention.migration_copy_key(swept, named)
-            if swept is None or not key.startswith(swept):
-                note_review_file(self._run, key)
+            note_review_file(self._run, key)  # voc-eval3 break: a swept link listed too
         elif not whole_source:
             note_review_file(self._run, key)
         elif key not in self._uploads_done:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_link_under_the_sources_own_folder_is_swept_and_not_listed _______
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py:32: in test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
    assert (swept in raw_keys(aws), swept in _review(aws)) == (False, False)
E   assert (False, True) == (False, False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
============================== 1 failed in 0.47s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

- **Tests the item.** A link under the erased source's own folder (`raw/tickets/…`) must be deleted by the source's sweep and not listed as kept.
- **Real path.** `handler.handle_event` runs the real retention worker, a whole-source erasure job, over moto DynamoDB and S3 (the store edges): the item scan, `ItemDeleter`, the sweep and the job's review list.
- **Not a tautology.** The keys, counts and the review list are literals of the test or read back from S3 and the job row.
- **Fails on the break.** With 7.154.00's branch back, the swept key is listed for review (line 32).
- **Stable.** Green 3/3 after the restore (and its file, 2 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/80 on tree be3f0fbb (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
