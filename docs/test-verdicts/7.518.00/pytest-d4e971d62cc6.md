---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run
digest: 365454070c0d85f49857fd00846c972a8f8038c14c2261da3a36317c61ad0a2e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run
```

## Break

In `voc-datalake/scripts/workspaces/migrate_discard.py`, `done['run_recorded'] = store.record_run(RUN_HOLDER_PREFIX + ws, done)` became `done['run_recorded'] = False  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_discard.py b/voc-datalake/scripts/workspaces/migrate_discard.py
--- a/voc-datalake/scripts/workspaces/migrate_discard.py
+++ b/voc-datalake/scripts/workspaces/migrate_discard.py
@@ -233,7 +233,7 @@
         return report(m1.REFUSED, reason=REQUEST_REFUSED, detail=str(error), workspace_id=ws, **record)
     else:
         done = report(m1.READY, outcome=DISCARD_REQUESTED, workspace_id=ws, job_status=job.get('status'), **record)
-    done['run_recorded'] = store.record_run(RUN_HOLDER_PREFIX + ws, done)
+    done['run_recorded'] = False  # voc-eval3 break
     return done
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheApply.test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run _
voc-datalake/lambda/shared/test/test_migrate_discard_script.py:196: in test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run
    assert [holder for holder, _ in fake.runs] == [script.RUN_HOLDER_PREFIX + WS]
E   AssertionError: assert [] == ['migration-d...X2Y4A5B6C7D8']
E     
E     Right contains one more item: 'migration-discard-ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_discard_script.py::TestTheApply::test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run
========================= 3 failed, 42 passed in 1.05s =========================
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

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_discard_script.py .         [100%]

============================== 1 passed in 1.69s ===============================
```

## Reasons

`test_reviewed_it_requests_the_discard_with_the_review_and_records_the_run`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
