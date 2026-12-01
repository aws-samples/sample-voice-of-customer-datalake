---
item: 7.206.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest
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

A fix in the csv_links DLQ redrive (7.205.00 in this tree). Its run lock, which `put_free_lock` lets another run take once it is an hour old, was never renewed, though a default `--apply` can outlast that hour, so a second redrive could start beside a long first one. Now an apply renews the lock every 10 minutes on the wall clock that its staleness uses (never the monotonic clock, which stops while the machine sleeps). A lock another run took over, or one this run cannot renew, stops the run at that point: the batches not reached are left in the queue, the report says why, and the exit code is 1. The scan is bounded to one renewal period.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest
```

Every run below is this command, run from the root of a scratch tree checked out at 6f7c469d0 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

A renewal refused because another run holds the lock is ignored, so the run goes on as if it still held it. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -329,3 +329,3 @@
         if is_conditional_check_failure(error):
-            raise RedriveLocked('the lock was taken over by another redrive: this run stopped') from error
+            return
         raise
```

## Red

```
____ test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest _____
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:408: in test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest
    assert (report.deleted, report.lock_lost, _visible(world)) == (1, True, 2)
E   assert (3, False, 0) == (1, True, 2)
E     
E     At index 0 diff: 3 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest
============================== 1 failed in 1.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **tests_item**: when another run took the lock over, this run stops at its next renewal: one batch redriven, the two not reached left visible in the queue, the other run's lock neither changed nor released, and the report says the lock was taken over.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
