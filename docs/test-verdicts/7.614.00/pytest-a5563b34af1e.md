---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them
digest: 94ca5a4285a2637bdcea61d3a55f789414a5ccdf28935c3b7090c6eb8693bd6e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

The Radar written before the settings. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -121,1 +121,1 @@
-                   'settings', 'radar')
+                   'radar', 'settings')
```

## Red

```
_ test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them _
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py:209: in test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them
    assert (entities.ENTITIES[-4:-2], entities.ENTITIES[-2:]) == (
E   AssertionError: assert (('engineerin..., 'settings')) == (('engineerin...gs', 'radar'))
E     
E     At index 1 diff: ('radar', 'settings') != ('settings', 'radar')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_engineering.py::test_the_engineering_entities_come_after_every_earlier_one_and_the_settings_after_them
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (the Radar written before the settings).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison of the last two entities gets them swapped.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
