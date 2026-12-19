---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
digest: 08365c5fbcec9c64de0acd0502ccd1c8e9d7fa55a3cee75982178931cbd0dd4f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
```



## Break

Fail_job's condition also passes for a row that exists in any status.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -287,7 +287,7 @@
     try:
         aggregates.update_item(Key=job_key(job_id, scope_from_message({'workspace_id': ws})),
                                UpdateExpression='SET #s = :failed, #e = :why, finished_at = :at',
-                               ConditionExpression='#s = :queued',
+                               ConditionExpression='attribute_exists(pk) OR #s = :queued',  # voc-eval break
                                ExpressionAttributeNames={'#s': 'status', '#e': 'error'},
                                ExpressionAttributeValues={':failed': 'failed', ':why': why, ':at': at,
                                                           ':queued': 'queued'})
```

## Red

```
___ test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued ___
<scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:304: in test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
    assert command.fail_job(wired.aggregates, wired.ws, report['job_id'], 'x', NOW.isoformat()) is False
E   AssertionError: assert True is False
E    +  where True = <function fail_job at 0xed36b2079220>(dynamodb.Table(name='agg'), 'ws_01MA72RPXZQKMKTTZEER67ZA8G', 'eg_46e5ab662c24', 'x', '2026-12-15T12:00:00+00:00')
E    +    where <function fail_job at 0xed36b2079220> = <module 'erase_gone_copies' from '<scratch>/voc-datalake/scripts/workspaces/erase_gone_copies.py'>.fail_job
E    +    and   dynamodb.Table(name='agg') = namespace(aws=<shared.test.test_erase_gone_copies_script.FakeAws object at 0xed36afcad010>, deployment=namespace(table...=dynamodb.Table(name='agg'), functions=<shared.test.test_erase_gone_copies_script.FakeLambda object at 0xed36afcac1a0>).aggregates
E    +    and   'ws_01MA72RPXZQKMKTTZEER67ZA8G' = namespace(aws=<shared.test.test_erase_gone_copies_script.FakeAws object at 0xed36afcad010>, deployment=namespace(table...=dynamodb.Table(name='agg'), functions=<shared.test.test_erase_gone_copies_script.FakeLambda object at 0xed36afcac1a0>).ws
E    +    and   '2026-12-15T12:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xed36b2f10750>()
E    +      where <built-in method isoformat of datetime.datetime object at 0xed36b2f10750> = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
============================== 1 failed in 1.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
============================== 1 passed in 1.86s ===============================
```

```
============================== 1 passed in 1.89s ===============================
```

```
============================== 1 passed in 1.83s ===============================
```

## Reasons

- **Tests the item.** The boto3 wiring fails the row of a failed invoke only while queued.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (fail_job's condition also passes for a row that exists in any status), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
