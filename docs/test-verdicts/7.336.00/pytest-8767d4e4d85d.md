---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
digest: c1cf46f2b949ceba0d199f08dd1331524ce5288bf64b639253a05727fc4e7111
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-h/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
@@ -1138,7 +1138,7 @@
         count_metric("RadarDuplicatesSkipped")
         return {"status": "skipped", "reason": "duplicate", "radar": True}
     count_metric("RadarFeedbackProcessed")
-    radar_changed.mark(scope)   # (the workspace's own Radar version, or the deployment's)
+    radar_changed.mark()   # (the workspace's own Radar version, or the deployment's)
     return {"status": "success", "feedback_id": feedback_id, "radar": True}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:217: in test_a_batch_bumps_the_workspaces_own_radar_version_only
E   AssertionError: assert None
E    +  where None = <built-in method get of dict object at 0xfc48d37238c0>('Item')
E    +    where <built-in method get of dict object at 0xfc48d37238c0> = {'ResponseMetadata': {'RequestId': 'rdNOpNqQQh9uGIQ8a0Bw2WQKqskCxFe6FTFfjx0GLyw31tHnsvBb', 'HTTPStatusCode': 200, 'HTT...t, 05 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'rdNOpNqQQh9uGIQ8a0Bw2WQKqskCxFe6FTFfjx0GLyw31tHnsvBb', 'HTTPStatusCode': 200, 'HTT...t, 05 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#radar', 'sk': 'version'})
E    +        where get_item = dynamodb.Table(name='radar').get_item
E    +          where dynamodb.Table(name='radar') = <processor.test.test_radar_workspace.World object at 0xfc48d1c30830>.table
E    +        and   {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#radar', 'sk': 'version'} = radar_version_key(WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_batch_bumps_the_workspaces_own_radar_version_only
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A batch bumps the workspaces own radar version only.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's review bumps the deployment's Radar version, not its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
