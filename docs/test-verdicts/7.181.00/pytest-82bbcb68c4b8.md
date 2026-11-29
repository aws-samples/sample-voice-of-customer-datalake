---
item: 7.181.00
test: voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
digest: c2170009c811fc1e7383cbf19de0a6f1fc46d7e6a73ebcd3bd8ea3df01ebf995
verdict: ACCEPT
evaluator: voc-eval/80
author: voc-mp-b/author
sha: 847fb881c
tree: be3f0fbbb66168c8a9a52d44829a04ab136f2eb4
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

`is_deletable_upload` also accepts a workspace's upload folder (`ws/…`), so the rule that deletes no longer keeps a foreign link.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -587,7 +587,7 @@
 
 def is_deletable_upload(key: str) -> bool:
     """Whether ``key`` is a whole file a whole-source erasure deletes itself: the deployment's CSV / JSON upload."""
-    return key.startswith(_WHOLE_UPLOAD_PREFIXES)
+    return key.startswith(_WHOLE_UPLOAD_PREFIXES) or key.startswith('ws/')
 
 
 def _raw_uri_key(item: Mapping[str, Any], bucket: str) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py:20: in test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
E   assert 0 == 1
FAILED voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_whole_source_erasure_lists_a_foreign_link_and_never_deletes_it
========================= 1 failed, 1 warning in 0.55s =========================
```

## Green

After `retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A deployment item of the erased source links a workspace's upload file; the erasure must delete the item and its own upload, keep the workspace's file and list it for review.
- **Real path.** `handler.handle_event` runs the real retention worker, a whole-source erasure job, over moto DynamoDB and S3 (the store edges): the item scan, `ItemDeleter`, the sweep and the job's review list.
- **Not a tautology.** The keys, counts and the review list are literals of the test or read back from S3 and the job row.
- **Fails on the break.** With a workspace's upload taken for one of the deployment's own, the run no longer deletes the item as it should: `deleted_items` is 0, not 1 (line 20).
- **Stable.** Green 3/3 after the restore (and its file, 2 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/80 on tree be3f0fbb (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
