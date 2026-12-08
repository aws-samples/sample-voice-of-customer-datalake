---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
digest: ce100f90b6d2fb48a3b87c4e400d582ec21c0b50ac45a3ea117b09385d328929
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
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

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py F          [100%]
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:56: in test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
E   AssertionError: assert (None, None) == ('ws_01M9ARCR...7HFPZEAV8NAM')
E     
E     At index 0 diff: None != 'ws_01M9ARCRVCPVBF7HFPZEAV8NAM'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_job_reaches_the_deployments_old_keys_and_defaults_own
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `runs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py .          [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Past the mark defaults job reaches the deployments old keys and defaults own.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the audit row no longer records job_workspace_id and as_deployment_of, so it does not say whose job it was), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
