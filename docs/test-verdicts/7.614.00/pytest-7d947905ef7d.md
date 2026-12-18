---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings
digest: 46b9bff757d39e292ef3b10e2388a0568d07e09ac6d27b4871682267578cd221
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 393644153e2db94805095fa4333268739193cf39
tree: 0e7c2dbb07485f984dc15893204b9c37500e7f76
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

An old checkpoint at an entity read as not exported. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/handler.py
+++ b/voc-datalake/lambda/jobs/workspace_export/handler.py
@@ -317,1 +317,1 @@
-        settings = flag_or(carried.get('settings_exported'), 'settings_exported', default=phase in ENTITIES)
+        settings = flag_or(carried.get('settings_exported'), 'settings_exported', default=False)
```

## Red

```
__ test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings ___
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py:92: in test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings
    assert (manifest['entities']['settings']['count'], manifest['settings']['note'],
E   assert (4, "Not in t...tings.", True) == (4, 'The work...ased.', False)
E     
E     At index 1 diff: "Not in this export: it was started by an earlier release and had already passed the point where the settings and the Radar are written when it resumed, so settings and radar are empty here. Export again to include the workspace's settings." != "The workspace's own settings (settings): every row of each kind of settings it keeps, as stored (its categories, dimensions, source policies, brand, company context and design system with its references, resolved problems, email inbox, in-app feedback and the leadership view's baselines), its plugins being in pl...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_a_run_resumed_at_an_entity_by_an_earlier_release_writes_the_settings
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (an old checkpoint at an entity read as not exported).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison gets the not-run note where the settings note is expected.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 0e7c2dbb at 393644153e2db94805095fa4333268739193cf39 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
