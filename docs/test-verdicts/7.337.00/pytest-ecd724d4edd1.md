---
item: 7.337.00
test: voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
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
@@ -1085,7 +1085,7 @@
 #: retention and erasure reach them (jobs/retention: a person's erasure, a window, a workspace's own job). Off, every
 #: stamped message from a workspace's scrapers, app connectors, review pages or uploads is refused here before any
 #: read (retried, then dead-lettered).
-WORKSPACE_RADAR_REVIEWS: bool = True
+WORKSPACE_RADAR_REVIEWS: bool = False
 
 
 class WorkspaceRadarRefusedError(Exception):
```

## Red

```
___ test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews ___
<scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py:174: in test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
    assert handler.WORKSPACE_RADAR_REVIEWS is True
E   assert False is True
E    +  where False = handler.WORKSPACE_RADAR_REVIEWS
FAILED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/processor/test/test_radar_workspace.py::test_the_switch_is_on_since_retention_reaches_a_workspaces_radar_reviews
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** The switch is on since retention reaches a workspaces radar reviews.
- **Real path.** The real retention worker (`jobs/retention`: its handler, Radar walk and copies) over moto tables and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the processor's switch is left off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.337.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.337.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
