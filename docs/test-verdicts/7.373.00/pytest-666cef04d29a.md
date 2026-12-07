---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
digest: 9fdf3aabcc052be2363faf0570a4a4d33424c7d288b8795a0b1bd3b75aa7f9d8
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

Every deployment-wide event reads the freeze and skips while it is set, not only the tick.

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -271,8 +271,9 @@
         metrics.add_metric(name="IngestorWorkspaceNotActive", unit="Count", value=1)
         _end_refused_run(event, scope, "workspace_not_active")
         return {"status": "refused", "reason": "workspace_not_active"}
-    if is_scheduled_tick(event):
-        fan_out_once(SOURCE_PLATFORM, event)
+    if is_scheduled_tick(event) or True:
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
========================= 1 failed, 1 warning in 0.13s =========================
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
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py .         [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the tick reads the freeze every other event runs as before.
- **Real path.** The real freeze read and ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every deployment-wide event reads the freeze and skips while it is set, not only the tick), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.373.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
