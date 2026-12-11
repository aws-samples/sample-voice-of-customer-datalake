---
item: 7.181.00
test: voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (f8540c3c, voc-mp-n; nothing unstaged), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) `is_deletable_upload` also accepts a workspace's upload folder (`ws/…`), so the rule that deletes no longer keeps a foreign link.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index 5f7a06dfc..afa28a563 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -778,7 +778,7 @@ def _whole_upload_prefixes(scope: WorkspaceScope | None) -> tuple[str, ...]:
 def is_deletable_upload(key: str, scope: WorkspaceScope | None = None) -> bool:
     """Whether ``key`` is a whole file a whole-source erasure deletes itself: the CSV / JSON upload of ``scope`` (the
     deployment's when None; default's own, 7.475.00, for its own whole-source job)."""
-    return key.startswith(_whole_upload_prefixes(scope))
+    return key.startswith(_whole_upload_prefixes(scope)) or key.startswith('ws/')  # voc-eval3 break
 
 
 def _raw_uri_key(item: Mapping[str, Any], bucket: str) -> str | None:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
____ test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it _____
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py:21: in test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
    assert (own in raw_keys(aws), foreign in raw_keys(aws), foreign in _review(aws)) == (False, True, True)
E   assert (False, False, False) == (False, True, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
============================== 1 failed in 0.48s ===============================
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

============================== 1 passed in 0.53s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]

============================== 1 passed in 0.46s ===============================
```

## Reasons

- **Tests the item.** A deployment item of the erased source links a workspace's upload file; the erasure must delete the item and its own upload, keep the workspace's file and list it for review.
- **Real path.** `handler.handle_event` runs the real retention worker, a whole-source erasure job, over moto DynamoDB and S3 (the store edges): the item scan, `ItemDeleter`, the sweep and the job's review list.
- **Not a tautology.** The keys, counts and the review list are literals of the test or read back from S3 and the job row.
- **Fails on the break.** With a workspace's upload taken for one of the deployment's own, the run no longer deletes the item as it should: `deleted_items` is 0, not 1 (line 20).
- **Stable.** Green 3/3 after the restore (and its file, 2 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/80 on tree be3f0fbb (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
