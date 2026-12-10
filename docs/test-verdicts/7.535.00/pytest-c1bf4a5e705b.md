---
item: 7.535.00
test: voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
digest: d27ecfa256cf0e4c6df979e6058b3079c9ec24e31c6e8d8fbd22e78c2fe98717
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `aggregates.put_item(Item=dict(record), ConditionExpression='attribute_not_exists(pk)')` became `aggregates.put_item(Item=dict(record))  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -272,7 +272,7 @@
     """Put a +1's tombstone unless one is stored at its key: an earlier try or run of the same job wrote it, and it
     stays as first written (its time included)."""
     try:
-        aggregates.put_item(Item=dict(record), ConditionExpression='attribute_not_exists(pk)')
+        aggregates.put_item(Item=dict(record))  # voc-eval3 break
     except ClientError as exc:
         if not is_conditional_check_failure(exc):
             raise
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______________ test_a_retry_keeps_the_first_tombstone_as_written _______________
voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py:208: in test_a_retry_keeps_the_first_tombstone_as_written
    assert stone['deidentified_at'] == '2026-12-10T01:00:00+00:00'
E   AssertionError: assert '2026-12-10T02:00:00+00:00' == '2026-12-10T01:00:00+00:00'
E     
E     - 2026-12-10T01:00:00+00:00
E     ?             ^
E     + 2026-12-10T02:00:00+00:00
E     ?             ^

FAILED voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py::test_a_retry_keeps_the_first_tombstone_as_written
======================== 1 failed, 216 passed in 34.62s ========================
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

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_workspace_erasure.py . [100%]

============================== 1 passed in 0.37s ===============================
```

## Reasons

The same job's second try at one +1 finds its tombstone stored and keeps it as first written: the record's time is the first try's, never the second's (tombstones are create-only), and the +1 ends re-keyed. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-g's patches (voc-lead.md 04:4x), re-judged here on voc-lead's carry fixes (a +1's tombstone create-only, every terminal write dropping the secret).
