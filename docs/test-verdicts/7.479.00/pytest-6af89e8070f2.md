---
item: 7.479.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
digest: 4f9e1db596aafd215cdc428a61ffe251526a3028b01ca8f7dc00278b0fe5b007
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 698db5706011bbda3d798443396de5e31dc25818
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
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

The test file run on this break; its section, red at its own assertion:

```
________ test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark ________
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:143: in test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
    _refused_inside_the_cut_over(aws, worker_context)
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:166: in _refused_inside_the_cut_over
    assert handler.CutOverUnderway.what_to_do in _job_row(aws)['error']
E   AssertionError: assert 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' in 'Run failed (ValueError)'
E    +  where 'the deployment is moving into the default workspace: start the whole-source erasure again once the cut-over has ended and writes are open' = <class 'jobs.retention.handler.CutOverUnderway'>.what_to_do
E    +    where <class 'jobs.retention.handler.CutOverUnderway'> = handler.CutOverUnderway

FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_defaults_job_fails_while_a_freeze_row_stands_with_no_mark
========================= 2 failed, 11 passed in 2.28s =========================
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

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.41s ===============================
```

## Reasons

Default active, no mark, the freeze row there: the worker refuses it, as every state with the freeze row standing (the route leaves the cut-over to this check). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over 2565b54ca (voc-eval3's 22:5x (12-08) line in voc-lead.md), its breaks run again here; judged as a fix: red with the fix reverted.
