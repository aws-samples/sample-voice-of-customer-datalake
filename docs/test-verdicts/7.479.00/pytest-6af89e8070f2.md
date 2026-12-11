---
item: 7.479.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
digest: d4500aa90713f1cad81956d8930d88cbea434a2e7ec2cee0a27fc0a2d75aaf8d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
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

Default's own whole-source erasure (7.475.00), its two follow-ups from train 30's carry: a job refused inside M3's cut-over fails with a name of its own and says what to do, and default's lock is pin…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `raise CutOverUnderway` became `raise ValueError('A whole-source erasure names default alone, once it is active')  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -558,7 +558,7 @@
         # Past the holder's check ``migrating_default`` answers default only with the mark AND the freeze row, so the
         # freeze row alone decides the cut-over (platform_workspaces.py).
         if deployment_frozen(listing):
-            raise CutOverUnderway
+            raise ValueError('A whole-source erasure names default alone, once it is active')  # voc-eval3 break
         return scope
     if field not in WORKSPACE_ERASE_FIELDS:
         raise ValueError('This erasure cannot name a workspace')
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________ test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark ________
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:143: in test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
    _refused_inside_the_cut_over(aws, worker_context)
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:166: in _refused_inside_the_cut_over
    assert handler.CutOverUnderway.what_to_do in _job_row(aws)['error']
E   AssertionError: assert 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' in 'Run failed (ValueError)'
E    +  where 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' = <class 'jobs.retention.handler.CutOverUnderway'>.what_to_do
E    +    where <class 'jobs.retention.handler.CutOverUnderway'> = handler.CutOverUnderway
----------------------------- Captured stdout call -----------------------------
{"level":"ERROR","location":"_run:1560","message":"Retention run failed","timestamp":"2026-12-11 12:00:00,372+0000","service":"test-voc","mode":"erase","error_type":"ValueError","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"_aws": {"Timestamp": 1796990400372, "CloudWatchMetrics": [{"Namespace": "VoC", "Dimensions": [["service"], ["service", "error_type"]], "Metrics": [{"Name": "RetentionRunFailed", "Unit": "Count"}]}]}, "service": "test-voc", "error_type": "ValueError", "RetentionRunFailed": 1}
------------------------------ Captured log call -------------------------------
ERROR    test-voc:handler.py:1560 Retention run failed
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
============================== 1 failed in 0.49s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.45s ===============================
```

## Reasons

Default active, no mark, the freeze row there: the worker refuses it, as every state with the freeze row standing (the route leaves the cut-over to this check). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 22:5x (12-08) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
