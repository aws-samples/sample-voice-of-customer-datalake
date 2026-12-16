---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

The switch's refusal is applied to the deployment's messages, not a workspace's: a stamped workspace message goes on to the brand read with the switch off.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1165,7 +1165,7 @@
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
__ test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing __
<scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py:184: in test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
    _deliver(_message(KEYS[WS]))
<scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py:56: in _deliver
    return handler.record_handler(MagicMock(body=json.dumps(body)))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/processor/handler.py:1270: in record_handler
    return _handled(raw_record)
           ^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/processor/handler.py:1287: in _handled
    return _process_record(raw_record)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/processor/handler.py:1356: in _process_record
    radar_result = _radar_result(raw_record, scope)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/processor/handler.py:1171: in _radar_result
    radar_brand = radar_brand_for(raw_record, scope)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/processor/handler.py:1123: in radar_brand_for
    return radar_brand_labels.label(radar_table, profiles, str(key), workspace=scope)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1176: in __call__
    return self._mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1180: in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<python>/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
    raise effect
E   AssertionError: brand read
FAILED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
============================== 1 failed in 0.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_off_refuses_a_stamped_workspace_message_and_stores_nothing
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **Tests the item.** The switch off refuses a stamped workspace message and stores nothing.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the switch's refusal is applied to the deployment's messages, not a workspace's: a stamped workspace message goes on to the brand read with the switch off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.336.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
