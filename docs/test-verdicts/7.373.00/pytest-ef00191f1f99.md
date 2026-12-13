---
item: 7.373.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
digest: fa77d18aa62e2e46f6e8fc5061cbbdc492cbfb4629ec1b56ff731d78ec28a9e3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The migration's freeze row and the first scheduled job that skips the deployment's branch while it is set (3h-M3s-1, "The scheduled jobs" in quiescence): each plugin's ingestion tick.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The freeze row is never read as set.

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -65,7 +65,7 @@
     (never read as not frozen: a job that cannot tell skips nothing silently, it fails and is retried)."""
     response = workspaces.get_item(Key=dict(FREEZE_KEY), ConsistentRead=True,
                                    ProjectionExpression=', '.join(FREEZE_READ_ATTRIBUTES))
-    return bool(response.get('Item'))
+    return False
 
 
 def aware_time(value: object) -> datetime | None:
```

## Red

```
____ test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run ____
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:69: in test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
    logger.info.assert_called_once_with(
E   AssertionError: expected call not found.
E   Expected: info("Scheduled tick's deployment-wide run skipped: the migration's freeze is set", extra={'plugin_id': 'test_source'})
E     Actual: info("Scheduled tick's deployment-wide run skipped: the deployment moved into default", extra={'plugin_id': 'test_source'})
E   
E   pytest introspection follows:
E   
E   Args:
E   assert ('Scheduled t...nto default',) == ('Scheduled t...eeze is set',)
E     
E     At index 0 diff: "Scheduled tick's deployment-wide run skipped: the deployment moved into default" != "Scheduled tick's deployment-wide run skipped: the migration's freeze is set"
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
============================== 1 failed in 0.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_the_tick_fans_out_then_skips_its_deployment_wide_run
============================== 1 passed in 0.19s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.27s ===============================
```

## Reasons

- **Tests the item.** While frozen the tick fans out then skips its deployment wide run.
- **Real path.** The real freeze read, the ingestion tick (`plugins/_shared/base_ingestor.py`, each plugin's handler) and M1's schedules check (`scripts/workspaces/migration_quiet.py`), against table doubles and the checkout; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a tick runs its deployment-wide run while the freeze is set), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the train's landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only: a `cast`, a `Generator` annotation; no assertion changed).
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.373.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's. The test file is the landing fix's, mirrored byte for byte from voc-lead's tree beside the frozen commit (types only). The break is in the freeze read the tick calls, shared/migration_freeze.py: the gate does not count plugins/ (the tick's own code) as product code.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.373.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.373.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0ed0a38e1 as 7.373.00, taken for voc-eval/248 (voc-lead's 03:56, which gave voc-eval2 the entries C1's files move): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
