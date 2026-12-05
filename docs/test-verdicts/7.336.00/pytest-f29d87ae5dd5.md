---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A brand key the workspace does not hold is taken under its own name instead of refused.

```diff
diff --git a/voc-datalake/lambda/shared/radar_routing.py b/voc-datalake/lambda/shared/radar_routing.py
--- a/voc-datalake/lambda/shared/radar_routing.py
+++ b/voc-datalake/lambda/shared/radar_routing.py
@@ -77,5 +77,5 @@
         if key not in labels:
             labels = self._labels(table, profiles, workspace, fresh=True)
         if key not in labels:
-            raise UnknownRadarBrandError(f'No Radar brand has the key {key!r}')
+            return key
         return labels[key]
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:227: in test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written
E   Failed: DID NOT RAISE UnknownRadarBrandError
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]
========================= 1 failed, 1 warning in 0.81s =========================
```

## Green

After `radar_routing.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A brand key the workspace does not hold is an unknown key and nothing is written.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a brand key the workspace does not hold is taken under its own name instead of refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
