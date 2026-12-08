---
item: 7.379.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_a_freeze_that_cannot_be_read_fails_the_tick_and_starts_none
digest: 0c7f69c173e5159050bd9e5357c0a2e3fb4b74903df4dab57c480bc2a77aabd3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents' heartbeat wakes no agent while the migration's freeze is set (3h-M3s-5, "The scheduled jobs" in quiescence): every agent it wakes is the deployment's (a workspace's agents run from 3g3-r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_a_freeze_that_cannot_be_read_fails_the_tick_and_starts_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 12's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c59e10e5c.

## Break

A freeze that cannot be read is taken as not frozen, so the tick wakes the agents.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -575,7 +575,10 @@
     raises, as a failed read does: never read as not frozen."""
     if not WORKSPACES_TABLE:
         raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")
-    return deployment_frozen(_table(WORKSPACES_TABLE))
+    try:
+        return deployment_frozen(_table(WORKSPACES_TABLE))
+    except Exception:
+        return False
 
 
 # Build the AWS clients during INIT, not on the first request (shared/warm_init.py).
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py F     [100%]
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py:59: in test_a_freeze_that_cannot_be_read_fails_the_tick_and_starts_none
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py::test_a_freeze_that_cannot_be_read_fails_the_tick_and_starts_none
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_freeze.py .     [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A freeze that cannot be read fails the tick and starts none.
- **Real path.** The real agents' heartbeat (`lambda/agents/heartbeat/handler.py`) with its tables and store as the suite wires them, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a freeze that cannot be read is taken as not frozen, so the tick wakes the agents), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/241 on voc-lead's train 12 as 7.379.00 (at c59e10e5c, tree d00f9abe), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.379.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
