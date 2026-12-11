---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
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

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
```

## Break

(Refitted to the code as it is now, the same rule: 7.479.00 split the worker's one condition into the holder's check and the cut-over's (the freeze row alone).) In `voc-datalake/lambda/jobs/retention/handler.py`, `or not is_migrations_default(aggregates, scope.ws) or migrating_default(listing) is not None; or deployment_frozen(listing)):` became `or migrating_default(listing) is not None; or deployment_frozen(listing)):  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index ba86d6891..bdbeaad60 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -552,8 +552,7 @@ def _named_workspace(job: dict[str, Any], listing: Any = None, aggregates: Any =
     scope = scope_from_message(job)
     field = job.get('field')
     if field == SOURCE_FIELD:
-        if (listing is None or aggregates is None or active_default(listing) != scope.ws
-                or not is_migrations_default(aggregates, scope.ws)):
+        if (listing is None or aggregates is None or active_default(listing) != scope.ws):  # voc-eval3 break
             raise ValueError('A whole-source erasure names default alone, once it is active')
         # Past the holder's check ``migrating_default`` answers default only with the mark AND the freeze row, so the
         # freeze row alone decides the cut-over (platform_workspaces.py).
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default ___
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:181: in test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
    _fails_untouched(aws, worker_context, _job(aws))
voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:174: in _fails_untouched
    assert (handler.handle_event(event, worker_context)['status'], _items(aws)) == ('failed', kept)
E   AssertionError: assert ('completed',...ACK#theirs')}) == ('failed', {(...ACK#theirs')})
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"WARNING","location":"_first_day:165","message":"Workspace erasure Scans voc-feedback: its workspace names no creation time","timestamp":"2026-12-11 12:00:00,489+0000","service":"test-voc","job_id":"er_00000000c0de","workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
WARNING  test-voc:item_walk.py:165 Workspace erasure Scans voc-feedback: its workspace names no creation time
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
============================== 1 failed in 0.68s ===============================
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

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py . [100%]

============================== 1 passed in 0.49s ===============================
```

## Reasons

A workspace made before 7.110.00 may hold the ``default`` slug, active, with no create-default record. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
