---
item: 7.206.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_run_with_a_failed_batch_exits_non_zero
digest: d71ab2b72349291988d7378728008bb09fcc7648cfed309d0cff87b3222b3bfb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 6f7c469d0
tree: 32cde5c331c88351badd480976de46764c056e19
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two fixes to the csv_links DLQ redrive (7.204.00), landed as 7.206.00. First, the run lock is renewed every 10 minutes on the wall clock, and a lock taken over or not renewable stops the run, its unreached batches left in the queue. Second, the MUST-FIX: the audit row, which is never erased, holds no personal data. `--operator` must be an id (a user sub or a role name), never an e-mail, and is refused before the owner is asked or any AWS client is made. Of the AWS identity only the role is kept, never a session or user name. A run that failed a batch, lost one to its hold or lost its lock exits 1.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_run_with_a_failed_batch_exits_non_zero
```

Every run below is this command, run from the root of a scratch tree checked out at 6f7c469d0 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

A run exits non-zero only when its lock was lost, not when a batch failed or its hold ran out (as before the MUST-FIX). In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -516,2 +516,2 @@
     # (a run that left batches in the queue, failed, lost to their hold or short of its lock, is not a success)
-    return 1 if report.lock_lost or report.failed or report.lost else 0
+    return 1 if report.lock_lost else 0
```

## Red

```
________________ test_a_run_with_a_failed_batch_exits_non_zero _________________
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:511: in test_a_run_with_a_failed_batch_exits_non_zero
    assert code == 1   # (its batch is left in the queue: a run that redrove nothing is not a success)
    ^^^^^^^^^^^^^^^^
E   assert 0 == 1
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_run_with_a_failed_batch_exits_non_zero
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_run_with_a_failed_batch_exits_non_zero
============================== 1 passed in 2.59s ===============================
```

```
============================== 1 passed in 2.57s ===============================
```

```
============================== 1 passed in 2.56s ===============================
```

## Reasons

- **tests_item**: a run whose batch failed (a throttled write) exits 1 with its batch left in the queue, and so does one whose batch's hold ran out: a run that redrove nothing is not reported as a success.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
