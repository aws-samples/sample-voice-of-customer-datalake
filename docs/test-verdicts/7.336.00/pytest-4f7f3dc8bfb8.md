---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_every_partition_a_workspace_review_writes_is_named_in_its_owner_list_first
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_every_partition_a_workspace_review_writes_is_named_in_its_owner_list_first
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

Only the first action's partition (the marker's) is named in the owner list, not the review's or its counters'.

```diff
diff --git a/voc-datalake/lambda/shared/radar_store.py b/voc-datalake/lambda/shared/radar_store.py
--- a/voc-datalake/lambda/shared/radar_store.py
+++ b/voc-datalake/lambda/shared/radar_store.py
@@ -184,7 +184,7 @@
     jobs/radar_scan/handler.py ``_list_owned`` does) before the review is written: a stop in between leaves at most a
     named empty partition, never an unnamed row."""
     partitions = dict.fromkeys(str((body.get('Item') or body['Key'])['pk'])
-                               for action in actions for body in action.values())
+                               for action in actions[:1] for body in action.values())
     for partition in partitions:
         view.put_item(owned_row(workspace, partition))
 
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:135: in test_every_partition_a_workspace_review_writes_is_named_in_its_owner_list_first
E   AssertionError: assert {'WS#ws_01JC3...RID#rival-co'} <= {'WS#ws_01JC3...RID#rival-co'}
E     
E     Extra items in the left set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#daily_total'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#daily_sentiment#negative'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#category_sentiment#billing#negative'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#ITEMS#2026-01'
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#daily_category#billing'
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_every_partition_a_workspace_review_writes_is_named_in_its_owner_list_first
```

## Green

After `radar_store.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every partition a workspace review writes is named in its owner list first.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (only the first action's partition (the marker's) is named in the owner list, not the review's or its counters'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
