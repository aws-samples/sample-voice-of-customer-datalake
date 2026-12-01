---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
digest: 0a62f778b0e9c75253900106c40f2033a587082b61135a5802f03183e6feca44
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 46e47f43a
tree: e6d8c6705ce21374583c3e625533f5f197c72433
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

The dry run takes the run lock, a row written in voc-aggregates and never released outside `--apply` (the break of this test's first verdict, reject-1). In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -360,4 +360,3 @@
     lock_renewed_at = now()
-    if apply:
-        take_lock(aggregates, run_id, lock_renewed_at)
+    take_lock(aggregates, run_id, lock_renewed_at)
     try:
```

(Restated by voc-eval2/1 at b0bf59887: 7.207.00 takes the lock at `lock_renewed_at`, the time its renewals count from.
The break is the same, the dry run taking the lock.)

## Red

```
_ test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible _
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:173: in test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
    assert _every_row(world) == before
E   AssertionError: assert {'feedback': ...00:00', ...}]} == {'feedback': ...gregates': []}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'aggregates': [{'pk': 'JOB#redrive', 'sk': 'CSVLINKS', 'job_id': 'fb080042184e495bb516314f6ae242d9', 'locked_at': '2026-11-30T12:00:00+00:00', ...}]} != {'aggregates': []}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

## Reasons

- **tests_item**: the dry run leaves every row of voc-feedback, voc-workspaces and voc-aggregates exactly as it was (a scan of each, before and after): no link, no audit row, no lock row. It deletes no message and releases both, and its report lists each scope's batch and each file by digest, never a URI or an id.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
