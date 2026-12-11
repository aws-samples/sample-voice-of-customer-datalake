---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_workspace_review_of_its_own_brand_is_stored_in_its_own_radar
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_workspace_review_of_its_own_brand_is_stored_in_its_own_radar
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A workspace's review is keyed under a wrong month partition of its Radar (`day[:8]`, not the month).

```diff
diff --git a/voc-datalake/lambda/shared/radar_store.py b/voc-datalake/lambda/shared/radar_store.py
--- a/voc-datalake/lambda/shared/radar_store.py
+++ b/voc-datalake/lambda/shared/radar_store.py
@@ -124,7 +124,7 @@
     day = radar_day(item)
     stored = {key: value for key, value in item.items() if key not in _FEEDBACK_INDEX_KEYS}
     stored.update({
-        'pk': scoped_pk(workspace, _items_pk(brand, day[:7])),
+        'pk': scoped_pk(workspace, _items_pk(brand, day[:8])),
         'sk': f"{day}#{item['feedback_id']}",
         'radar_day': day,
         'radar_brand': brand,
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:109: in test_a_workspace_review_of_its_own_brand_is_stored_in_its_own_radar
E   AssertionError: assert [('WS#ws_01JC..., 'Rival Co')] == [('WS#ws_01JC..., 'Rival Co')]
E     
E     At index 0 diff: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#ITEMS#2026-01-', 'rival-co', 'Rival Co') != ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#RADAR#rival-co#ITEMS#2026-01', 'rival-co', 'Rival Co')
E     Use -v to get more diff
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_workspace_review_of_its_own_brand_is_stored_in_its_own_radar
========================= 1 failed, 1 warning in 0.71s =========================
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
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace review of its own brand is stored in its own radar.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's review is keyed under a wrong month partition of its Radar (`day[:8]`, not the month)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.336.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
