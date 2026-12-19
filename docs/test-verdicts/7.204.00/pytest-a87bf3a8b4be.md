---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on
digest: 07ea2b43d4c1a2cd1f660f3e6c86797e69f710aa6be768e282fdc708b51e7b32
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An operator's script redrives the `csv_links` batches lost to the processing DLQ, so each item's `also_in_files`
names the upload file again and an erasure of that item lists the file.
- Dry run by default: it writes and deletes nothing, and releases every message it held.
- `--apply` needs `--operator`, the operator's named `--profile` and a typed `redrive`. It then, per batch:
  - checks the batch's workspace again;
  - runs the processor's own conditional link writes, which create nothing;
  - records one `AUDIT#delete` row (counts and digests, the operator and the AWS identity);
  - only then deletes the message.
- A batch whose write, record or delete fails stays in the queue, and one run at a time holds a lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

A batch whose audit row could not be written has its message deleted anyway. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -310,5 +310,5 @@
     except (ClientError, BotoCoreError):
         report.failed += 1
-        report.not_released += release(sqs, url, [held.message])
-        return
-    report.deleted += 1
+        sqs.delete_message(QueueUrl=url, ReceiptHandle=held.message.receipt)
+        return
+    report.deleted += 1
```

## Red

```
__ test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on ___
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:276: in test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on
    assert (report.failed, report.deleted, len(_audit(world)), _visible(world)) == (1, 1, 1, 1)
E   assert (1, 1, 1, 0) == (1, 1, 1, 1)
E     
E     At index 3 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on
============================== 1 failed in 3.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on
============================== 1 passed in 2.97s ===============================
```

```
============================== 1 passed in 2.96s ===============================
```

```
============================== 1 passed in 2.96s ===============================
```

## Reasons

- **tests_item**: a refused audit row (the store's error, at the store edge) leaves that batch failed and visible in the queue, and the run goes on to the next batch, recorded and deleted.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
