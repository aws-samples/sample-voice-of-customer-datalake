---
item: 7.518.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end
```

## Break

In `voc-datalake/lambda/jobs/workspace_delete/handler.py`, `if self.discard is not None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/handler.py b/voc-datalake/lambda/jobs/workspace_delete/handler.py
--- a/voc-datalake/lambda/jobs/workspace_delete/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/handler.py
@@ -389,7 +389,7 @@
         page under the migration lock, let go after it (discard_lock.py)."""
         while True:
             self._check_time()
-            if self.discard is not None:
+            if False:  # voc-eval3 break
                 self.discard.before_page()
             try:
                 batch = sweep.pages(self.ctx, self.run.cursor)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheJob.test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end _
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:154: in test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end
    assert set(holders) == {HOLDER}
E   AssertionError: assert {None, 'migra...6C7D8#c0ffee'} == {'migration-d...6C7D8#c0ffee'}
E     
E     Extra items in the left set:
E     None
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end
======================== 2 failed, 15 passed in 10.21s =========================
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

============================== 1 passed in 4.21s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 4.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]

============================== 1 passed in 4.22s ===============================
```

## Reasons

`test_a_discard_sweeps_each_page_under_the_lock_and_lets_go_of_it_at_the_end`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
