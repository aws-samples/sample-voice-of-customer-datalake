---
item: 7.527.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py::test_no_alarm_without_the_hard_delete
digest: d79590b3023c9345a3f4fe3f9b40e930998fe8b28931cde45a9c5084329e6eb3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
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
@@ -325,7 +325,7 @@
         alarms.append(_engineering_denied_reads_alarm(targets))
     if targets.retention_service:
         alarms.append(_retention_alarm(targets))
-    if targets.workspace_delete_service:
+    if True:  # voc-eval3 break
         alarms.append(_workspace_delete_alarm(targets))
     return alarms
 
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py F [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py:26: in test_no_alarm_without_the_hard_delete
E   AssertionError: assert 'workspace-delete-needs-operator' not in {'workspace-delete-needs-operator': {'AlarmName': 'voc-alerts-123456789012-us-east-1-workspace-delete-needs-operator',...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}}
E    +  where {'workspace-delete-needs-operator': {'AlarmName': 'voc-alerts-123456789012-us-east-1-workspace-delete-needs-operator',...armActions': ['arn:aws:sns:us-east-1:123456789012:voc-ops-alarms'], 'ComparisonOperator': 'GreaterThanThreshold', ...}} = _alarms({'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms', 'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-123456789012-us-ea
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py::test_no_alarm_without_the_hard_delete
========================= 1 failed, 1 warning in 0.14s =========================
```

## Green

After `ops_alerts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_needs_operator_alarm.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** No alarm without the hard delete.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the needs-operator alarm is built even without the hard delete), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
