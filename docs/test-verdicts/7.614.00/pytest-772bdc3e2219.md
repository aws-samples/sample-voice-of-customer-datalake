---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it
digest: aa3912213c5de377c0644b08deb2a7a0f29f2a394a3745a84608466bbf39c788
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

An old run past the entities not saying the Radar is out. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -803,1 +803,1 @@
-        not_exported['settings'] = not_exported['radar'] = SETTINGS_NOT_RUN
+        not_exported['settings'] = SETTINGS_NOT_RUN
```

## Red

```
_ test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py:95: in test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it
    assert (manifest['entities']['radar']['count'], manifest['not_exported'].get('radar')) == (
E   assert (0, None) == (0, "Not in t...'s settings.")
E     
E     At index 1 diff: None != "Not in this export: it was started by an earlier release and had already passed the point where the settings and the Radar are written when it resumed, so settings and radar are empty here. Export again to include the workspace's settings."
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_a_run_resumed_past_the_entities_by_an_earlier_release_says_its_radar_is_not_in_it
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (an old run past the entities not saying the Radar is out).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison gets `None` where the not-run note is expected.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
