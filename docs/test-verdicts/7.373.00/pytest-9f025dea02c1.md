---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
digest: ae700f2f0e19b7a6c471ea02781dae0a9405f43a9023a761ee357ebe28a7e7ce
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

A freeze read with no row reads as set.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -65,7 +65,7 @@
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
     response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
-    return bool(response.get('Item'))
+    return True
 
 
 def aware_time(value: object) -> datetime | None:
```

## Red

```
________ test_without_the_freeze_the_tick_fans_out_then_runs_as_before _________
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:83: in test_without_the_freeze_the_tick_fans_out_then_runs_as_before
    assert result == {'status': 'success', 'items_processed': 3}
E   AssertionError: assert {'status': 's...yment_frozen'} == {'status': 's...processed': 3}
E     
E     Differing items:
E     {'status': 'skipped'} != {'status': 'success'}
E     Left contains 1 more item:
E     {'reason': 'deployment_frozen'}
E     Right contains 1 more item:
E     {'items_processed': 3}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
============================== 1 failed in 0.26s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_without_the_freeze_the_tick_fans_out_then_runs_as_before
============================== 1 passed in 0.21s ===============================
```

```
============================== 1 passed in 0.20s ===============================
```

```
============================== 1 passed in 0.21s ===============================
```

## Reasons

- **Tests the item.** Without the freeze the tick fans out then runs as before.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a tick skips its deployment-wide run though the freeze is not set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the train's landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only: a `cast`, a `Generator` annotation; no assertion changed).
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only). The break is in the freeze read the tick calls, shared/migration_freeze.py: the gate does not count plugins/ (the tick's own code) as product code.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.373.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
