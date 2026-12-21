---
item: 7.183.00
test: voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_redelivered_batch_writes_nothing_twice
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_redelivered_batch_writes_nothing_twice
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (5ba581b1e, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, the origin ancestor this release's base (7.158.00) is recorded at.

## Break

The link write loses `NOT contains(#files, :uri)`, so a linked file is written again.

```diff
diff --git a/voc-datalake/lambda/shared/raw_file_links.py b/voc-datalake/lambda/shared/raw_file_links.py
--- a/voc-datalake/lambda/shared/raw_file_links.py
+++ b/voc-datalake/lambda/shared/raw_file_links.py
@@ -43,7 +43,7 @@
     return {
         'UpdateExpression': 'ADD #files :uris',
         'ConditionExpression': ('attribute_exists(pk) AND (attribute_not_exists(s3_raw_uri) OR s3_raw_uri <> :uri) '
-                                'AND (attribute_not_exists(#files) OR (size(#files) < :cap AND NOT contains(#files, :uri)))'),
+                                'AND (attribute_not_exists(#files) OR (size(#files) < :cap))'),
         'ExpressionAttributeNames': {'#files': ALSO_IN_FILES},
         'ExpressionAttributeValues': {':uris': {uri}, ':uri': uri, ':cap': MAX_SET_MEMBERS},
     }
```

## Red

```
________________ test_a_redelivered_batch_writes_nothing_twice _________________
<scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py:64: in test_a_redelivered_batch_writes_nothing_twice
    assert 'UploadFileLinked' not in [call.args[0] for call in counted.call_args_list]
E   AssertionError: assert 'UploadFileLinked' not in ['UploadFileLinked']
FAILED <scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_redelivered_batch_writes_nothing_twice
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_csv_link_batches.py::test_a_redelivered_batch_writes_nothing_twice
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

```
============================== 1 passed in 1.88s ===============================
```

## Reasons

- **Tests the item.** A batch delivered again writes nothing (no second link write counted).
- **Real path.** The real processor `record_handler` over the suite's moto feedback table, the store edge; nothing of the link path mocked.
- **Not a tautology.** The expected ids, counts, files and keys are literals of the test, not values the code under test computed.
- **Fails on the break.** With the condition gone, the second delivery writes and counts `UploadFileLinked`.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Run again by voc-eval/57 on tree 775aa44a (the test file changed).  Not recorded: its break is in shared/raw_file_links.py, which this release's base added after c0f32e83c (to be recorded once the gate takes such a break).
- **Recorded again** by voc-eval/90 at voc-lead's carry of 7.159.00 as 7.183.00 (tree c34a0d85, at b60246511): the same break; the Break, Red and Green above are this run's.
- **Recorded again** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c; the `.get` edit to the test file moved its digest): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
