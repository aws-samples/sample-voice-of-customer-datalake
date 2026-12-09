---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
digest: 13d3a7caa442380de4bc89f6c8371b8598bc33607d9ed71575352754601d3f1f
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) An erasure by email carried as the deployment drops the flag and runs as default's own walk instead of failing.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..b724b2644 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -457,7 +457,7 @@ def _as_the_deployment(run: dict[str, Any], scope: WorkspaceScope, workspaces: A
         raise ValueError("The run's carried scope names another workspace than its job")
     if str(run.get('field')) not in REVERSE_REACH_FIELDS or workspaces is None:
         if carried is not None:
-            raise ValueError('The run was carried as the deployment for a field that never runs so')
+            run.pop(AS_DEPLOYMENT_OF, None)  # voc-eval break
         # an erasure by email keeps its own walk (run as the deployment it would reach every workspace), and so does
         # default's own whole-source job (7.475.00: default's lock alone, its own folders alone)
         return False
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_an_erasure_by_email_carried_as_the_deployment_fails ___________
voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py:34: in test_an_erasure_by_email_carried_as_the_deployment_fails
    assert handler.handle_event(event, worker_context)['status'] == 'failed'
E   AssertionError: assert 'completed' == 'failed'
E     
E     - failed
E     + completed
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,285+0000","service":"test-voc","workspace_id":"ws_01M9DASFRTTHFC3X60T8GKRG95"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py::test_an_erasure_by_email_carried_as_the_deployment_fails
============================== 1 failed in 1.49s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.45s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach_carried.py .  [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** An erasure by email carried as the deployment fails.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an erasure by email carried as the deployment drops the flag and runs as default's own walk instead of failing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
