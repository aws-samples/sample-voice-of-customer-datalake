---
item: 7.527.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py::test_no_alarm_without_the_hard_delete
digest: e34c6af2e6def94b4231a562b8de54f9fe86f55bfadb388530673cd94cd6cfb2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: e25cf6149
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

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py::test_no_alarm_without_the_hard_delete
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

The needs-operator alarm is built even without the hard delete.

```diff
diff --git a/voc-datalake/lambda/shared/ops_alerts.py b/voc-datalake/lambda/shared/ops_alerts.py
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -420,7 +420,7 @@
     if targets.retention_service:
         alarms.append(_retention_alarm(targets))
         alarms.append(_migration_hold_alarm(targets))   # 7.534.00
-    if targets.workspace_delete_service:
+    if True:  # voc-eval3 break
         alarms.append(_workspace_delete_alarm(targets))
     for number, chunk in enumerate(_chunks(targets.freeze_services), start=1):
         slug = 'deployment-freeze-unreadable' if number == 1 else f'deployment-freeze-unreadable-{number}'
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py:26: in test_no_alarm_without_the_hard_delete
E   AssertionError: assert 'workspace-delete-needs-operator' not in {'workspace-delete-needs-operator': {'AlarmName': 'voc-alerts-123456789012-us-east-1-workspace-delete-needs-operator',...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}}
E    +  where {'workspace-delete-needs-operator': {'AlarmName': 'voc-alerts-123456789012-us-east-1-workspace-delete-needs-operator',...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}} = _alarms({'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms', 'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-123456789012-us-ea
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py::test_no_alarm_without_the_hard_delete
========================= 1 failed, 1 warning in 0.12s =========================
```

## Green

After `ops_alerts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

## Reasons

- **Tests the item.** No alarm without the hard delete.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the needs-operator alarm is built even without the hard delete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.527.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
