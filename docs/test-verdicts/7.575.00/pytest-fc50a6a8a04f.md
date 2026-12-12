---
item: 7.575.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_alarms_description_names_a_malformed_mark_too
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

The route split's slices A (7.566.00) and B (7.567.00), their review follow-ups (docs/multi-workspace.md, the cut-over's precondition (e4)): a malformed cut-over mark is logged and counted once per c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_alarms_description_names_a_malformed_mark_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 55's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59f896d7e.

## Break

The alarm's description tells the operator to search the logs for "malformed" instead of the cache log line's own phrase "names no workspace".

```diff
diff --git a/voc-datalake/lambda/shared/ops_alerts.py b/voc-datalake/lambda/shared/ops_alerts.py
--- a/voc-datalake/lambda/shared/ops_alerts.py
+++ b/voc-datalake/lambda/shared/ops_alerts.py
@@ -346,7 +346,7 @@
     'MIGRATION#freeze, MIGRATION#mark and SLUG#default in voc-workspaces (logs: "could not be read"; the chat stream '
     'counts under its service voc-chat-stream). It also counts a cut-over mark that was read but names no workspace, '
     'once per container, so the alarm can return to OK while default\'s shared stores\' writes stay refused. The '
-    'metric does not tell the two apart; the logs do (error_type MalformedMark, "names no workspace"). Fix: set the '
+    'metric does not tell the two apart; the logs do (error_type MalformedMark, "malformed"). Fix: set the '  # voc-eval break
     'mark\'s migrated_to to default\'s workspace id, then recycle every function, since a container keeps what it saw.')
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py F        [100%]
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py:56: in test_the_alarms_description_names_a_malformed_mark_too
E   assert '"names no workspace"' in "M3's freeze row, the cut-over's mark or the default slug's guard could not be read, so writes answered 503 deployment...et the mark's migrated_to to default's workspace id, then recycle every function, since a container keeps what it saw."
FAILED voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py::test_the_alarms_description_names_a_malformed_mark_too
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `ops_alerts.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_deployment_freeze_alarm.py .        [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The alarms description names a malformed mark too.
- **Real path.** The real API handlers and shared/deployment_freeze.py run over moto's tables, the cut-over's mark and freeze rows written as M3 writes them; the logger is a stand-in where the test counts its lines. Nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the alarm's description tells the operator to search the logs for "malformed" instead of the cache log line's own phrase "names no workspace"), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 55 as 7.575.00 (at 59f896d7e, tree d8940c41), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-d's 5dddf6e52 (as 7.591.00, a working number), on this same break; the Red here is this run's.
