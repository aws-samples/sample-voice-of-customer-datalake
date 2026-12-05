---
item: 7.184.00
test: voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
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
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py F                [100%]
voc-datalake/lambda/api/test/test_paste_confirm_once.py:78: in test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
E   AssertionError: assert (200, None, 1) == (409, 'paste_importing', 0)
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_paste_confirm_once.py::test_a_confirm_that_fails_after_it_may_have_written_keeps_its_claim
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `manual_import_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_paste_confirm_once.py .                [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A confirm that fails after it may have archived or queued keeps its claim: the retry is refused, nothing sent.
- **Real path.** The real manual-import route end to end in a workspace over the suite's moto tables and S3, with a recording queue client, the edges; a failure is injected only where the test says.
- **Not a tautology.** The expected statuses, codes, counts and files are literals of the test, not values the code under test computed.
- **Fails on the break.** With the claim let go, the retry runs (line 77).
- **Stable.** Green 3/3 after the restore; no sleep (the claim times are set relative to now).
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/65 after the first round's REJECT (its .reject-1.md: red only by a KeyError while the assertion was built): the test now reads the answer with `body.get`, and the same break is red at the comparison itself (Red above), then green 3/3, in a scratch tree equal to the author's.
- **Recorded** by voc-eval/92 at voc-lead's carry of 7.167.00 as 7.185.00 (tree 4cc0667c, at 7cc46c459; the test's `.get('code')` edit came with it): the same break, red at the test's comparison; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
