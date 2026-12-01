---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_one_run_at_a_time_and_the_lock_is_released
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_one_run_at_a_time_and_the_lock_is_released
```

Every run below is this command, run from the root of a scratch tree checked out at 6f7c469d0 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

`--apply` no longer takes the lock. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -354,4 +354,4 @@
     lock_renewed_at = now()
-    if apply:
-        take_lock(aggregates, run_id, lock_renewed_at)
+    if False:
+        take_lock(aggregates, run_id, lock_renewed_at)
     try:
```

(Restated by voc-eval2/1 at b0bf59887: 7.207.00 takes the lock at `lock_renewed_at`. The break is the same, `--apply`
taking no lock.)

## Red

```
_______________ test_one_run_at_a_time_and_the_lock_is_released ________________
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:274: in test_one_run_at_a_time_and_the_lock_is_released
    with pytest.raises(script.RedriveLocked):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE RedriveLocked
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_one_run_at_a_time_and_the_lock_is_released
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_one_run_at_a_time_and_the_lock_is_released
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: an `--apply` while another run holds the lock is refused (`RedriveLocked`), and a run's own lock is released at its end (`released_at`).
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
