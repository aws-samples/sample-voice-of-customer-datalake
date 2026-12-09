---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold
digest: 3f3e266df594e8047baf5a9e496e2ea9a1535dc50bc5f87d10bb81f8f349666e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/discard_lock.py`, `return waiting is not None and not waiting.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)` became `return False  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
--- a/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/discard_lock.py
@@ -53,7 +53,7 @@
     def _yields(self) -> bool:
         """Whether an erasure (a holder that is not the migration's) marked the lock as wanted and has not taken it."""
         waiting = migration_lock.wanted(self.table, self.now())
-        return waiting is not None and not waiting.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)
+        return False  # voc-eval3 break
 
     def before_page(self) -> None:
         """Hold the lock for the next page, or ``OutOfTime`` (the job hands over and tries again)."""
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheLockOfAPage.test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold _
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:99: in test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold
    assert seen == [None, 'erasure-r1']
E   AssertionError: assert [] == [None, 'erasure-r1']
E     
E     Right contains 2 more items, first extra item: None
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheLockOfAPage::test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold
========================= 1 failed, 16 passed in 8.90s =========================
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

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.36s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 0.38s ===============================
```

## Reasons

`test_an_erasure_that_wants_the_lock_goes_first_even_past_the_requests_hold`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
