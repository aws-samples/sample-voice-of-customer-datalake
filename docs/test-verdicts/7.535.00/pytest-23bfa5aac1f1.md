---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
digest: e66bdf10828ab616366af2db441a47a0fa3f5bcf4105734ff06e7a42d013f8ca
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: 529f652d9b572359259105d12d7c2a484ba15ca2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The feedback boards' migration follow-up (on 7.520.00): a supporter erased between M2 and M3 counts once in default, and the audience rebuild no longer refuses into…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
```

## Break

In `voc-datalake/lambda/jobs/retention/runs.py`, `if drop_rekey_key:` became `if False:  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -467,7 +467,7 @@
         values[':error'] = error
     # A finished job waits for nothing: a run that ended while it waited for the migration lock leaves no note.
     expression += f' REMOVE {WAITING_FOR}'
-    if drop_rekey_key:
+    if False:  # voc-eval3 break
         expression += ', #rekey'
         names['#rekey'] = REKEY_KEY_FIELD
     table, key = _job_row(aggregates_table, run)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheErasureJobRow.test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it _
voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py:166: in test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
    assert ('rekey_key' in row, row['status']) == (not drop, status)
E   AssertionError: assert (True, 'completed') == (False, 'completed')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
======================== 2 failed, 215 passed in 33.79s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.36s ===============================
```

## Reasons

The secret lives only while the job is unfinished: the write that ends it, asked to, removes it (completed or failed alike); a write not asked keeps it, so the drop is the write's own and nothing else's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
