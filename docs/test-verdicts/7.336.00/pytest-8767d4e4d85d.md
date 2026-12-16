---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
digest: 36509cdb67c3c6d3770d3d1395d9e74d34b0abe5e96c5cf962b543b51df6898c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h/author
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

Radar's brand claims R1: a workspace's message stamped with one of its own Radar brands is stored in its own Radar (the review, its marker and counters under `WS#{ws}#RADAR…`, through its view, each partition named in its owner list first, its own Radar version bumped); any other key is an unknown brand, nothing written; behind the processor's switch, off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A workspace's review bumps the deployment's Radar version, not its own.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1151,7 +1151,7 @@
         count_metric("RadarDuplicatesSkipped")
         return {"status": "skipped", "reason": "duplicate", "radar": True}
     count_metric("RadarFeedbackProcessed")
-    radar_changed.mark(scope)   # (the workspace's own Radar version, or the deployment's)
+    radar_changed.mark()   # (the workspace's own Radar version, or the deployment's)
     return {"status": "success", "feedback_id": feedback_id, "radar": True}
 
 
```

## Red

```
___________ test_a_batch_bumps_the_workspaces_own_radar_version_only ___________
<scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py:217: in test_a_batch_bumps_the_workspaces_own_radar_version_only
    assert world.table.get_item(Key=radar_version_key(A)).get('Item')
E   AssertionError: assert None
E    +  where None = <built-in method get of dict object at 0xf608215eeac0>('Item')
E    +    where <built-in method get of dict object at 0xf608215eeac0> = {'ResponseMetadata': {'RequestId': 'eSe8pvTUg9zJYhGcM9zkQlE9AE5dujV69L4EBsHntfFULgYVpRqQ', 'HTTPStatusCode': 200, 'HTT...d, 16 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'eSe8pvTUg9zJYhGcM9zkQlE9AE5dujV69L4EBsHntfFULgYVpRqQ', 'HTTPStatusCode': 200, 'HTT...d, 16 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#radar', 'sk': 'version'})
E    +        where get_item = dynamodb.Table(name='radar').get_item
E    +          where dynamodb.Table(name='radar') = <processor.test.test_radar_workspace.World object at 0xf608217fee40>.table
E    +        and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#radar', 'sk': 'version'} = radar_version_key(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **Tests the item.** A batch bumps the workspaces own radar version only.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's review bumps the deployment's Radar version, not its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.336.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
