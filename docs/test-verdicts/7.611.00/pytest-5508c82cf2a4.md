---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
```



## Break

A job already finished no longer frees the lock.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -568,7 +568,7 @@
         _release(aggregates, run)
         raise
     if job is None:
-        _release(aggregates, run)
+        pass  # voc-eval break
         return {'status': 'nothing_to_do'}
     if job.get('delta') != run['delta'] or job.get(WORKSPACE_FIELD) != run[WORKSPACE_FIELD]:
         # the event names another pass or workspace than the job row it claims: never walked
```

## Red

```
_______________________ test_a_finished_job_runs_nothing _______________________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:280: in test_a_finished_job_runs_nothing
    assert migration_lock.holder(aws['aggregates'], datetime.now(UTC)) is None
E   AssertionError: assert 'erasure-eg_0123456789ab' is None
E    +  where 'erasure-eg_0123456789ab' = <function holder at 0xee778129e560>(dynamodb.Table(name='test-aggregates'), datetime.datetime(2026, 12, 17, 12, 0, 0, 540996, tzinfo=datetime.timezone.utc))
E    +    where <function holder at 0xee778129e560> = migration_lock.holder
E    +    and   datetime.datetime(2026, 12, 17, 12, 0, 0, 540996, tzinfo=datetime.timezone.utc) = <built-in method now of type object at 0xc563c6522cb8>(datetime.timezone.utc)
E    +      where <built-in method now of type object at 0xc563c6522cb8> = datetime.now
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_finished_job_runs_nothing
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **Tests the item.** A finished job runs nothing.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a job already finished no longer frees the lock), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
