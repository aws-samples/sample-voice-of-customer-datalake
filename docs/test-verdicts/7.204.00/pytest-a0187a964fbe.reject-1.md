---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
digest: 2150ef3b1af5e2a7ca6217fb4d647f66e3c0e4dbb7a4d1181892d4c25f7d689c
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 04458a09a
tree: f7e6d7db8f5b5915c9157f4a60fd5aca9e1107e3
checks:
  tests_item: false
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The redrive's dry run (the default) writes and deletes nothing. It links no id, records no audit row, takes no lock
and deletes no message, and it releases every message it held, so the queue holds what it held.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
```

Run from the root of a scratch tree checked out at 04458a09a (the author's committed tree), with `-c`, `--rootdir` and
the node id pointing into it (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The dry run takes the run lock, a row written in voc-aggregates. `release_lock` runs only under `--apply`, so the row
is left behind. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -316,3 +316,2 @@
     run_id = uuid.uuid4().hex
-    if apply:
-        take_lock(aggregates, run_id, now())
+    take_lock(aggregates, run_id, now())
```

## Red

Not red: the test passes with the dry run writing (and keeping) the lock row. The whole file's 16 tests pass too.

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible
============================== 1 passed in 1.54s ===============================
```

## Reasons

- **tests_item / fails_on_break (false).** The test checks the dry run's links (`also_in_files`), the `AUDIT#delete`
  rows (`_audit` queries that one partition) and the queue's counts. A write anywhere else in the three tables passes,
  and so does a dry run that takes the lock without releasing it. That one is a real cost: the next `--apply`, the
  owner's, is refused (`RedriveLocked`) for up to an hour. The test's name and the release say the dry run writes
  nothing; the test pins only links and audit rows.
- **What to fix (tests first):** after the dry run, assert that voc-aggregates and voc-workspaces hold exactly what
  the world put there (a scan of each, compared with a scan taken before the run), and that voc-feedback is unchanged
  too (its scan before and after). This is the "nothing written" the item says, whatever row a future change would
  add.
- **real_path, not_tautology, stable_3x, runs_in_gate (true).** The real `run` over moto's SQS and DynamoDB,
  literals, a stable run, in the testpaths.
