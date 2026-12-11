---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
digest: ae5b7c0fbfc862de5f3d376bbf72fa26258460cf2d72becdcb2f61768eb23ebb
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

The switch's refusal is applied to the deployment's messages, not a workspace's: a stamped workspace message goes on to the brand read with the switch off.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1152,7 +1152,7 @@
     Radar and a key the workspace does not hold is refused as one that exists nowhere (``radar_brand_for``); off (an
     operator's hotfix), a stamped workspace message raises ``WorkspaceRadarRefusedError`` (counted).
     """
-    if scope is not None and raw_record.get('radar_brand_key') and not WORKSPACE_RADAR_REVIEWS:
+    if scope is None and raw_record.get('radar_brand_key') and not WORKSPACE_RADAR_REVIEWS:
         count_metric("WorkspaceRadarRefused")
         raise WorkspaceRadarRefusedError("a workspace's Radar takes no reviews while WORKSPACE_RADAR_REVIEWS is off")
     radar_brand = radar_brand_for(raw_record, scope)
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:184: in test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
voc-datalake/lambda/processor/test/test_radar_workspace.py:56: in _deliver
voc-datalake/lambda/processor/handler.py:1264: in record_handler
voc-datalake/lambda/processor/handler.py:1332: in _process_record
voc-datalake/lambda/processor/handler.py:1158: in _radar_result
voc-datalake/lambda/processor/handler.py:1118: in radar_brand_for
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1176: in __call__
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1180: in _mock_call
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
E   AssertionError: brand read
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The switch off refuses a stamped workspace message and stores nothing.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the switch's refusal is applied to the deployment's messages, not a workspace's: a stamped workspace message goes on to the brand read with the switch off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.336.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
