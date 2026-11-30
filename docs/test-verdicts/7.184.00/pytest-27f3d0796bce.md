---
item: 7.184.00
test: voc-datalake/lambda/api/test/test_paste_files_named.py::test_the_same_review_pasted_twice_is_two_items_each_naming_its_own_paste_file
digest: cc46530fb4c808226e8877c19d82e8ae74c93f1d91824408b248924d08ea6d52
verdict: ACCEPT
evaluator: voc-eval/91
author: voc-mp-b/author
sha: 5f460b29c
tree: b3a2c18365ecd89c7227c3855b8becebb375d385
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A paste is imported once: `POST /scrapers/manual/confirm` claims the job with one conditional write before it archives or queues anything, so a second confirm (a retry, a second click, two racing) is refused with a 409 that carries the first import's count and time, and writes no second paste file. A confirm that fails before it writes lets its claim go; one that may have written keeps it until it is stale (15 minutes); a review the queue refused leaves the paste confirmable, each confirm its own run. A pasted review's id carries its job, so each paste's item names its own file.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_paste_files_named.py::test_the_same_review_pasted_twice_is_two_items_each_naming_its_own_paste_file
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (122fa7d1f, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

A pasted review's id no longer carries its job (`manual-{idx}`).

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -361,7 +361,7 @@
     source_origin = job.get('source_origin', 'unknown')
     source_url = job.get('source_url', '')
     return {
-        'id': f"manual-{job_id}-{idx}",
+        'id': f"manual-{idx}",
         'source_platform': 'manual_import',
         'source_origin': source_origin,
         'source_channel': source_origin,  # Use detected source as channel
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_files_named.py F                 [100%]
voc-datalake/lambda/api/test/test_paste_files_named.py:36: in test_the_same_review_pasted_twice_is_two_items_each_naming_its_own_paste_file
E   AssertionError: assert ('success', 'skipped') == ('success', 'success')
E     
E     At index 1 diff: 'skipped' != 'success'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_paste_files_named.py::test_the_same_review_pasted_twice_is_two_items_each_naming_its_own_paste_file
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_files_named.py .                 [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_files_named.py .                 [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_files_named.py .                 [100%]
========================= 1 passed, 1 warning in 0.65s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The same review pasted twice is two items, each naming its own paste file, neither skipped as the other's duplicate.
- **Real path.** The real confirm message builder and the real processor `record_handler` over the suite's moto feedback table.
- **Not a tautology.** The expected statuses, codes, counts and files are literals of the test, not values the code under test computed.
- **Fails on the break.** With ids without the job, the second paste is skipped as a duplicate (line 36).
- **Stable.** Green 3/3 after the restore; no sleep (the claim times are set relative to now).
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c): the same break; the Break, Red and Green above are this run's.
