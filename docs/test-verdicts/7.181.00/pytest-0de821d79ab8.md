---
item: 7.181.00
test: voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (f8540c3c, voc-mp-n; nothing unstaged), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at c0f32e83c, as voc-lead asked.

## Break

7.154.00's branch put back in `ItemDeleter._whole_upload`: a linked key that is no upload file of the item's own scope is listed for review without going through `_one_upload`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/copies.py b/voc-datalake/lambda/jobs/retention/copies.py
--- a/voc-datalake/lambda/jobs/retention/copies.py
+++ b/voc-datalake/lambda/jobs/retention/copies.py
@@ -155,10 +155,16 @@
         # deployment's own CSV / JSON uploads (``retention.is_deletable_upload``) and lists every other key, except
         # one under the erased source's own folder, which its sweep deletes and so is not listed as kept.
         first = retention.whole_upload_key(item, self._bucket)
-        keys: list[str] = [] if first is None else [first]
-        keys += [key for key in raw_file_links.linked_keys(item, self._bucket) if key not in keys]
-        for key in keys:
-            self._one_upload(item, key)
+        if first is not None:
+            self._one_upload(item, first)
+        for key in raw_file_links.linked_keys(item, self._bucket):
+            if key == first:
+                continue
+            if retention.is_upload_file(item, key):
+                self._one_upload(item, key)
+            else:
+                # (a stored link that is no upload file of the item's own scope: listed, never deleted for it)
+                note_review_file(self._run, key)
         if item.get(raw_file_links.LINKED_FILES_MORE) is True:
             # (more files than the item records: its scope's upload folders are listed for review instead)
             for prefix in raw_file_links.upload_folders(item):
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py:32: in test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
E   assert (False, True) == (False, False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py::test_a_link_under_the_sources_own_folder_is_swept_and_not_listed
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_foreign_link_never_deleted.py . [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link under the erased source's own folder (`raw/tickets/…`) must be deleted by the source's sweep and not listed as kept.
- **Real path.** `handler.handle_event` runs the real retention worker, a whole-source erasure job, over moto DynamoDB and S3 (the store edges): the item scan, `ItemDeleter`, the sweep and the job's review list.
- **Not a tautology.** The keys, counts and the review list are literals of the test or read back from S3 and the job row.
- **Fails on the break.** With 7.154.00's branch back, the swept key is listed for review (line 32).
- **Stable.** Green 3/3 after the restore (and its file, 2 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/80 on tree be3f0fbb (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
