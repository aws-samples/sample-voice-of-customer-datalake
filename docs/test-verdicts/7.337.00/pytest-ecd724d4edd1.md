---
item: 7.337.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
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

Radar's brand claims R2: voc-retention reaches a workspace's Radar reviews (a deployment's erasure by email and a window every scope's; a job that names a workspace its own only, by its owner list, never a Scan), each workspace's own Radar version bumped; the processor's switch on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

The processor's switch is left off.

```diff
diff --git a/voc-datalake/lambda/processor/handler.py b/voc-datalake/lambda/processor/handler.py
--- a/voc-datalake/lambda/processor/handler.py
+++ b/voc-datalake/lambda/processor/handler.py
@@ -1080,7 +1080,7 @@
 #: retention and erasure reach them (jobs/retention: a person's erasure, a window, a workspace's own job). The
 #: producers still may not stamp one in a workspace until R3, so in practice only a redrive reaches this path. Kept as
 #: a switch an operator's hotfix can turn off; off, a workspace's stamped message is refused here before any read.
-WORKSPACE_RADAR_REVIEWS: bool = True
+WORKSPACE_RADAR_REVIEWS: bool = False
 
 
 class WorkspaceRadarRefusedError(Exception):
```

## Red

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py F             [100%]
voc-datalake/lambda/processor/test/test_radar_workspace.py:174: in test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
E   assert False is True
E    +  where False = handler.WORKSPACE_RADAR_REVIEWS
FAILED voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/processor/test/test_radar_workspace.py .             [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The switch is on since retention reaches a workspaces radar reviews.
- **Real path.** The real retention worker (`jobs/retention`: its handler, Radar walk and copies) over moto tables and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the processor's switch is left off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.337.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
