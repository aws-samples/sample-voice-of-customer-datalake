---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
digest: eb3edc721c41447974949dcc17363c839891044d50cc0778733018cc5b6a576f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
@@ -266,7 +266,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:297: in test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
E   AssertionError: assert True is False
E    +  where True = <function fail_job at 0xfe2d2a4cc300>(dynamodb.Table(name='agg'), 'ws_01MA1XZ7ZQRZPN3A72AQ3RZ11Q', 'eg_01c7b581712d', 'x', '2026-12-15T12:00:00+00:00')
E    +    where <function fail_job at 0xfe2d2a4cc300> = <module 'erase_gone_copies' from 'voc-datalake/scripts/workspaces/erase_gone_copies.py'>.fail_job
E    +    and   dynamodb.Table(name='agg') = namespace(aws=<shared.test.test_erase_gone_copies_script.FakeAws object at 0xfe2d2c034050>, deployment=namespace(table...=dynamodb.Table(name='agg'), functions=<shared.test.test_erase_gone_copies_script.FakeLambda object at 0xfe2d299578c0>).aggregates
E    +    and   'ws_01MA1XZ7ZQRZPN3A72AQ3RZ11Q' = namespace(aws=<shared.test.test_erase_gone_copies_script.FakeAws object at 0xfe2d2c034050>, deployment=namespace(table...=dynamodb.Table(name='agg'), functions=<shared.test.test_erase_gone_copies_script.FakeLambda object at 0xfe2d299578c0>).ws
E    +    and   '2026-12-15T12:00:00+00:00' = <built-in method isoformat of datetime.datetime object at 0xfe2d2abaf3f0>()
E    +      where <built-in method isoformat of datetime.datetime object at 0xfe2d2abaf3f0> = datetime.datetime(2026, 12, 15, 12, 0, tzinfo=datetime.timezone.utc).isoformat
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_the_boto3_wiring_fails_the_row_of_a_failed_invoke_only_while_queued
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

## Reasons

- **Tests the item.** The boto3 wiring fails the row of a failed invoke only while queued.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (fail_job's condition also passes for a row that exists in any status), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
