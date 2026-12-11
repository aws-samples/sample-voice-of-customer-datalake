---
item: 7.184.00
test: voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
digest: 7f554408badaf999d405cb6ecf72588e471754269f4702f48a55b69a8acd29a3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

A paste is imported once: `POST /scrapers/manual/confirm` claims the job with one conditional write before it archives or queues anything, so a second confirm (a retry, a second click, two racing) is refused with a 409 that carries the first import's count and time, and writes no second paste file. A confirm that fails before it writes lets its claim go; one that may have written keeps it until it is stale (15 minutes); a review the queue refused leaves the paste confirmable, each confirm its own run. A pasted review's id carries its job, so each paste's item names its own file.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (122fa7d1f, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

The confirm no longer marks that it may have written, so a failure after the archive step lets its claim go.

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -388,7 +388,7 @@
     unreadable: list[str] = []
     built = [_confirmed_review_message(review, idx, job, job_id, None) for idx, review in enumerate(reviews)]
     if progress is not None:
-        progress['written'] = True   # (from here on a raw copy or a message may exist: the claim is kept)
+        pass
     messages, mode = prepare_messages(
         s3, RAW_DATA_BUCKET, built, profile, now, connector_id=_PASTE_WRITER, scope=scope, unreadable=unreadable,
     )
```

## Red

```
_____ test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim ______
<scratch>/voc-datalake/lambda/api/test/test_paste_confirm_once.py:78: in test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
    assert (status, body.get('code'), world.sqs.send_message.call_count) == (409, 'paste_importing', 0)
E   AssertionError: assert (200, None, 1) == (409, 'paste_importing', 0)
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
============================== 1 failed in 1.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

## Reasons

- **Tests the item.** A confirm that fails after it may have archived or queued keeps its claim: the retry is refused, nothing sent.
- **Real path.** The real manual-import route end to end in a workspace over the suite's moto tables and S3, with a recording queue client, the edges; a failure is injected only where the test says.
- **Not a tautology.** The expected statuses, codes, counts and files are literals of the test, not values the code under test computed.
- **Fails on the break.** With the claim let go, the retry runs (line 77).
- **Stable.** Green 3/3 after the restore; no sleep (the claim times are set relative to now).
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/92 at voc-lead's carry of 7.167.00 as 7.185.00 (tree 4cc0667c, at 7cc46c459; the test's `.get('code')` edit came with it): the same break, red at the test's comparison; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.184.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
