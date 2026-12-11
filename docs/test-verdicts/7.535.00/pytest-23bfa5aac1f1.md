---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
digest: a5c0bd262016b71af1f6241ee0a9d28a9ed7ee9141d38aa5567036a2cd1cf3d4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheErasureJobRow.test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it _
voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py:164: in test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
    assert ('rekey_key' in row, row['status']) == (not drop, status)
E   AssertionError: assert (True, 'completed') == (False, 'completed')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py::TestTheErasureJobRow::test_the_write_that_ends_a_job_drops_its_secret_and_one_not_asked_keeps_it
============================== 1 failed in 0.41s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_handler_mutation.py .       [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

The secret lives only while the job is unfinished: the write that ends it, asked to, removes it (completed or failed alike); a write not asked keeps it, so the drop is the write's own and nothing else's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
- **Re-recorded** by voc-eval3/1: Moved at train 40's freeze (37139a4a8): 7.538.00's two pin edits in test_handler_mutation.py moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
