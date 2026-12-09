---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
digest: 491dfe1bc01741abb78c61699668c01e0b55a8aa83b327db3674089807918319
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

The audit row no longer records job_workspace_id and as_deployment_of, so it does not say whose job it was.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/runs.py b/voc-datalake/lambda/jobs/retention/runs.py
--- a/voc-datalake/lambda/jobs/retention/runs.py
+++ b/voc-datalake/lambda/jobs/retention/runs.py
@@ -114,7 +114,7 @@
 # ``_named_workspace``); ``job_workspace_id`` and ``as_deployment_of`` (7.469.00): a default's job run as the
 # deployment's scope past the mark, its row default's (D4: the audit row says whose job it was).
 _AUDIT_OPTIONAL: Final = ('job_id', 'field', 'source', 'value_hash', 'cutoffs', 'legal_basis', 'legal_bases',
-                          'erased_sources', 'workspace_id', 'skipped', 'job_workspace_id', 'as_deployment_of')
+                          'erased_sources', 'workspace_id', 'skipped')  # voc-eval break
 
 
 def new_run(event: Mapping[str, Any], mode: str) -> dict[str, Any]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own _
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:56: in test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
    assert (audit.get('job_workspace_id'), audit.get('as_deployment_of')) == (default, default)   # D4: whose job
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert (None, None) == ('ws_01M9DASF...W2V33EYTDE8S')
E     
E     At index 0 diff: None != 'ws_01M9DASFSERFGAW2V33EYTDE8S'
E     Use -v to get more diff
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,306+0000","service":"test-voc","workspace_id":"ws_01M9DASFSERFGAW2V33EYTDE8S"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
============================== 1 failed in 0.59s ===============================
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

voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]

============================== 1 passed in 0.50s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** Past the mark defaults job reaches the deployments old keys and defaults own.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the audit row no longer records job_workspace_id and as_deployment_of, so it does not say whose job it was), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
