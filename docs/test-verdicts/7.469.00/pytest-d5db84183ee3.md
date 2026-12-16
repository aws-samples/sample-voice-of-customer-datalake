---
item: 7.469.00
test: voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
digest: f50d5f7cab15ff9fbd4a09c0f42481ff21fba00d642d54bb5282c23ba6bb573e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4's reverse reach (the Mac's 08:51 decision (A), a precondition of the mark): past the mark, an erasure naming the migration's default also reaches the deployment's old keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 29's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e1b8b3850.

## Break

(Refitted to the code as it is now, the same rule: the break's own line, on the code as train 31 left it (its context moved).) An erasure by email is no longer kept on its own walk; past the mark it runs as the deployment's scope and reaches every workspace.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
index 54594d549..421768957 100644
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -479,7 +479,7 @@
     carried = run.get(AS_DEPLOYMENT_OF)
     if carried is not None and carried != scope.ws:
         raise ValueError("The run's carried scope names another workspace than its job")
-    if str(run.get('field')) not in REVERSE_REACH_FIELDS or workspaces is None:
+    if workspaces is None:  # voc-eval3 break
         if carried is not None:
             raise ValueError('The run was carried as the deployment for a field that never runs so')
         # an erasure by email keeps its own walk (run as the deployment it would reach every workspace), and so does
```

## Red

```
_______ test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk ________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py:115: in test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
    assert 'jane' in _left(aws, WS)   # never every workspace's: run as the deployment, email would reach them all
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert 'jane' in {'john'}
E    +  where {'john'} = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...}, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_reverse_reach.py::test_past_the_mark_defaults_erasure_by_email_keeps_its_own_walk
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.34s ===============================
```

```
============================== 1 passed in 1.35s ===============================
```

## Reasons

- **Tests the item.** Past the mark defaults erasure by email keeps its own walk.
- **Real path.** The real retention worker's handler (lambda/jobs/retention/handler.py, runs.py, migration_hold.py, engineering_lineage.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an erasure by email is no longer kept on its own walk; past the mark it runs as the deployment's scope and reaches every workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 29 as 7.469.00 (at e1b8b3850, tree 1ea02c5e), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
