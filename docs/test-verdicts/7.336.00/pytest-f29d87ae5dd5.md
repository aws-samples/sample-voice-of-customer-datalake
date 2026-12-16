---
item: 7.336.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]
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
_ test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand] _
<scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py:227: in test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written
    with pytest.raises(UnknownRadarBrandError) as refused:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE UnknownRadarBrandError
FAILED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_a_brand_key_the_workspace_does_not_hold_is_an_unknown_key_and_nothing_is_written[bramble-brand]
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **Tests the item.** A brand key the workspace does not hold is an unknown key and nothing is written.
- **Real path.** The real processor (`processor/handler.py`), `shared/radar_store.py` and `shared/radar_routing.py` over a moto radar table, the model calls stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a brand key the workspace does not hold is taken under its own name instead of refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.336.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.336.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
