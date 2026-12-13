---
item: 7.404.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
digest: b3c4d0acb53a21505a2d5846403eb6f44f727b78a85291d2b5e32b5793fb05cd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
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
@@ -809,7 +809,6 @@
         # skipped (fail-closed: the next tick runs it).
         if not self._record_scheduled_run():
             metrics.add_metric(name="IngestorRunNotRecorded", unit="Count", value=1)
-            self._audit("plugin.skipped", False, {"reason": "run_not_recorded"})
             return {"status": "skipped", "reason": "run_not_recorded"}
 
         self._audit("plugin.invoked", True)
```

## Red

```
__________ test_a_skipped_run_leaves_an_audit_event_beside_its_metric __________
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py:101: in test_a_skipped_run_leaves_an_audit_event_beside_its_metric
    audit.assert_called_once_with('plugin.skipped', 'test_source', False, {'reason': 'run_not_recorded'})
E   AssertionError: Expected 'emit_audit_event' to be called once. Called 0 times.
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
============================== 1 failed in 0.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_scheduled_run.py::test_a_skipped_run_leaves_an_audit_event_beside_its_metric
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

## Reasons

- **Tests the item.** A skipped run leaves an audit event beside its metric.
- **Real path.** The real ingestion tick (`plugins/_shared/base_ingestor.py`) and M1's reader of its run rows (`scripts/workspaces/migration_quiet.py`), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a run skipped for want of its row leaves only a metric, no audit event), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.404.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.404.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.404.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
