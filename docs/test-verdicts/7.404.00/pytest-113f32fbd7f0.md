---
item: 7.404.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
digest: 6ab004fc724a830b2ec2ec62d57ad87f9f3c20642ea998c13baeb37c390e96be
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: 688a5a0a4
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

3h-M1 item 5, scheduled_ingestor_runs: a deployment-wide scheduled ingestor run records itself, so the migration's dry run sees one under way.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

A run skipped for want of its row leaves only a metric, no audit event.

```diff
diff --git a/voc-datalake/plugins/_shared/base_ingestor.py b/voc-datalake/plugins/_shared/base_ingestor.py
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -758,7 +758,6 @@
         # skipped (fail-closed: the next tick runs it).
         if not self._record_scheduled_run():
             metrics.add_metric(name="IngestorRunNotRecorded", unit="Count", value=1)
-            self._audit("plugin.skipped", False, {"reason": "run_not_recorded"})
             return {"status": "skipped", "reason": "run_not_recorded"}
 
         self._audit("plugin.invoked", True)
```

## Red

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py F  [100%]
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py:101: in test_a_skipped_run_leaves_an_audit_event_beside_its_metric
E   AssertionError: Expected 'emit_audit_event' to be called once. Called 0 times.
FAILED voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `base_ingestor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py .  [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A skipped run leaves an audit event beside its metric.
- **Real path.** The real ingestion tick (`plugins/_shared/base_ingestor.py`) and M1's reader of its run rows (`scripts/workspaces/migration_quiet.py`), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run skipped for want of its row leaves only a metric, no audit event), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.404.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.404.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
