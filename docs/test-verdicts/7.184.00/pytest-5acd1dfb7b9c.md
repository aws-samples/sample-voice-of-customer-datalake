---
item: 7.184.00
test: voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_each_confirm_of_a_paste_the_queue_refused_once_is_its_own_run
digest: 686fa72787c647505c139cc9c34579ca4712d17dc4646abfb48d07b50a6e8e2a
verdict: ACCEPT
evaluator: voc-eval/232
author: voc-mp-b/author
sha: dcf96b117
tree: 3986cfb25db4fa73eae6325aef677a866bc1f566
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_each_confirm_of_a_paste_the_queue_refused_once_is_its_own_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (122fa7d1f, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

A confirm whose review the queue refused still marks the paste imported.

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -408,7 +408,7 @@
 
     if aggregates_table is None:
         raise ConfigurationError('Table not configured')
-    if errors:
+    if False:
         # (7.184.00) a review the queue refused: the paste stays confirmable, so confirming it again sends it (the
         # reviews queued already are skipped as duplicates, each naming the file it was queued with)
         aggregates_table.update_item(
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py F                [100%]
voc-datalake/lambda/api/test/test_paste_confirm_once.py:99: in test_each_confirm_of_a_paste_the_queue_refused_once_is_its_own_run
E   assert (200, 1, [1]) == (200, 2, [0, 1])
E     
E     At index 1 diff: 1 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_each_confirm_of_a_paste_the_queue_refused_once_is_its_own_run
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each confirm of a paste the queue refused once is its own run in the import history (one failed, one not).
- **Real path.** The real manual-import route end to end in a workspace over the suite's moto tables and S3, with a recording queue client, the edges; a failure is injected only where the test says.
- **Not a tautology.** The expected statuses, codes, counts and files are literals of the test, not values the code under test computed.
- **Fails on the break.** With the paste marked imported, the second confirm makes no run of its own (line 98).
- **Stable.** Green 3/3 after the restore; no sleep (the claim times are set relative to now).
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/65 on tree a5775f83 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Recorded** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c): the same break; the Break, Red and Green above are this run's.
- **Recorded** by voc-eval/92 at voc-lead's carry of 7.167.00 as 7.185.00 (tree 4cc0667c, at 7cc46c459; the test's `.get('code')` edit came with it): the same break, red at the test's comparison; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
