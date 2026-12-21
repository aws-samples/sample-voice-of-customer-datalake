---
item: 7.183.00
test: voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_failed_link_write_fails_the_message_after_trying_every_id
digest: ba2ae96439e34d384a4ae5d5dc75449f9892c7f3eae0723af70a03ed1b2fe101
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A CSV dataset upload's unchanged rows link the file it archived: the API queues one `csv_links` message per batch of 100 of their ids (the source, the ids, the file's URI; no key, no text), under the request's workspace; the processor links each stored item's `also_in_files` with the conditional write a skipped duplicate uses (never creating an item, nothing twice, keys derived from the message's workspace, source and id, a failed write failing the message after every id was tried); the count (`links_queued`) is in the answer and the import history, a refused batch left out of it and said.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_failed_link_write_fails_the_message_after_trying_every_id
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The batch stops at its first failed write (raises at once).

```diff
diff --git a/voc-datalake/lambda/shared/csv_links.py b/voc-datalake/lambda/shared/csv_links.py
--- a/voc-datalake/lambda/shared/csv_links.py
+++ b/voc-datalake/lambda/shared/csv_links.py
@@ -115,6 +115,6 @@
         try:
             counts.add(link_file(view, batch.s3_raw_uri, key, bucket))
         except (ClientError, BotoCoreError) as error:
             counts.failed += 1
-            on_failure(error)
+            return counts
     return counts
```

(Restated by voc-eval2/1 at 46218482d: 7.205.00 moved the processor's link loop into `shared/csv_links.py`
`link_batch`, so the same break, stopping at the first failed write, is made there.)

## Red

```
_______ test_a_failed_link_write_fails_the_message_after_trying_every_id _______
<scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py:115: in test_a_failed_link_write_fails_the_message_after_trying_every_id
    assert len(tried) == 2
E   AssertionError: assert 1 == 2
E    +  where 1 = len(['FEEDBACK#64c53abae95b594e066e01db4e142477'])
FAILED <scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_failed_link_write_fails_the_message_after_trying_every_id
============================== 1 failed in 1.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_failed_link_write_fails_the_message_after_trying_every_id
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.92s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

## Reasons

- **Tests the item.** A failed write fails the message only after every id was tried, so the rest are linked.
- **Real path.** The real processor `record_handler` over the suite's moto feedback table, the store edge; nothing of the link path mocked.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the early stop, only one id is tried (`len(tried) == 2` fails).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c; the `.get` edit to the test file moved its digest): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
