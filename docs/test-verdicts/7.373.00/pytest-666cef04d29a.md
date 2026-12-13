---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
digest: ae700f2f0e19b7a6c471ea02781dae0a9405f43a9023a761ee357ebe28a7e7ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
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

Every deployment-wide event reads the freeze and skips while it is set, not only the tick. (Refitted at train 57, 7.581.00, to the code as route-split slice C1 left it: the same break of the same rule; same two lines; the body under them now reads `closed := _deployment_frozen()` and words the skip with branch_skip and branch_closed_because, which are unaffected.)

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -283,2 +283,3 @@
-    if is_scheduled_tick(event):
-        fan_out_once(SOURCE_PLATFORM, event)
+    if is_scheduled_tick(event) or True:  # voc-eval2 break
+        if is_scheduled_tick(event):  # voc-eval2 break
+            fan_out_once(SOURCE_PLATFORM, event)
```

## Red

```
_ test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty] __
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:210: in test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before
    assert base_ingestor.run_in_workspace(dict(event), run) == {'status': 'success'}
E   AssertionError: assert {'status': 's...yment_frozen'} == {'status': 'success'}
E     
E     Differing items:
E     {'status': 'skipped'} != {'status': 'success'}
E     Left contains 1 more item:
E     {'reason': 'deployment_frozen'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
============================== 1 failed in 0.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_only_the_tick_reads_the_freeze_every_other_event_runs_as_before[empty]
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

## Reasons

- **Tests the item.** Only the tick reads the freeze every other event runs as before.
- **Real path.** The real freeze read and ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler), against table doubles; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (every deployment-wide event reads the freeze and skips while it is set, not only the tick), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.373.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.373.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
