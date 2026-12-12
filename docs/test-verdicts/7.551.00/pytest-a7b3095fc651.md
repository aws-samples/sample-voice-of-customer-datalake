---
item: 7.551.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_chat_streams_metric_is_the_alarms
digest: 12d868db0935693e2f78ceb9ca088a1e0db4e2ee24d6e84e7cf0dbae123a8feb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 59f896d7e
tree: d8940c411a27d74b0f53f3a93f6e09debbda295d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_chat_streams_metric_is_the_alarms
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the alarm watches a metric name the chat stream does not emit (refitted to the code as it is now)

```diff
diff --git a/voc-datalake/lambda/shared/ops_alerts.py b/voc-datalake/lambda/shared/ops_alerts.py
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -110,7 +110,7 @@
 # also counts a cut-over mark that was read but is malformed (names no workspace: error type MalformedMark), once per
 # container, when the container first records it (the route split's slice B).
 FREEZE_METRICS_NAMESPACE: Final = 'VoC'
-FREEZE_UNREADABLE_METRIC: Final = 'DeploymentFreezeUnreadable'
+FREEZE_UNREADABLE_METRIC: Final = 'DeploymentFreezeReadFailed'  # voc-eval break
 
 # Deliberately simple and linear (every repetition is bounded or separated by a
 # literal): a local part, one `@`, then two or more dot-separated domain labels.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py F        [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py:85: in test_the_chat_streams_metric_is_the_alarms
E   AssertionError: assert 'DeploymentFreezeUnreadable' == 'DeploymentFreezeReadFailed'
E     
E     - DeploymentFreezeReadFailed
E     ?                 ^   - ^  -
E     + DeploymentFreezeUnreadable
E     ?                 ^^^    ^
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_chat_streams_metric_is_the_alarms
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `ops_alerts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The chat streams metric is the alarms.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the alarm watches a metric name the chat stream does not emit), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 59f896d7e): 7.575.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own changed lines, refitted to the files as they are now (7.575.00 moved the lines around them). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
