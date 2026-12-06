---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
digest: 2e88c28efb4b3a9f3bb9e4a5db811c5728ad5ac05afac5fbbfa036a35adbcfe3
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

Every deployment-wide event reads the freeze, not only the tick.

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -263,8 +263,9 @@
         metrics.add_metric(name="IngestorWorkspaceNotActive", unit="Count", value=1)
         _end_refused_run(event, scope, "workspace_not_active")
         return {"status": "refused", "reason": "workspace_not_active"}
-    if is_scheduled_tick(event):
-        fan_out_once(SOURCE_PLATFORM, event)
+    if is_scheduled_tick(event) or _deployment_frozen() or True:
+        if is_scheduled_tick(event):
+            fan_out_once(SOURCE_PLATFORM, event)
         # After the fan-out, so the workspaces still run: a read that fails raises (Lambda's retry finds the claim
         # and reads the freeze again), never read as not frozen.
         if _deployment_frozen():
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py F         [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:174: in test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before
E   AssertionError: assert {'status': 's...yment_frozen'} == {'status': 'success'}
E     
E     Differing items:
E     {'status': 'skipped'} != {'status': 'success'}
E     Left contains 1 more item:
E     {'reason': 'deployment_frozen'}
E     Use -v to get more diff
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
========================= 1 failed, 1 warning in 0.11s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the tick reads the freeze every other event runs as before.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (every deployment-wide event reads the freeze, not only the tick), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the train's landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only: a `cast`, a `Generator` annotation; no assertion changed).
