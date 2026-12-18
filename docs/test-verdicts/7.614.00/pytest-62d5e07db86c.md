---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_workspaces_own_settings_are_exported_and_no_fallback_row
digest: 69c84d6bea687fce12dce589af3420f0189f44c91f55f5fd5fb7ea007329954a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_workspaces_own_settings_are_exported_and_no_fallback_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

The pages stop after the first kind. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -569,1 +569,1 @@
-        return Page(rows, {'kind': SETTINGS_KINDS[following], 'start': None} if following < len(SETTINGS_KINDS) else None)
+        return Page(rows, None)
```

## Red

```
______ test_the_workspaces_own_settings_are_exported_and_no_fallback_row _______
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py:52: in test_the_workspaces_own_settings_are_exported_and_no_fallback_row
    assert sorted((row['pk'], row['sk']) for row in rows) == [
E   AssertionError: assert [] == [('WS#ws_01JC...m', 'config')]
E     
E     Right contains 4 more items, first extra item: ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SETTINGS#brand', 'config')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_workspaces_own_settings_are_exported_and_no_fallback_row
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_workspaces_own_settings_are_exported_and_no_fallback_row
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (the pages stop after the first kind).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison gets `[]` where the design system's row is expected; the fallback partition read fails the run at the store's scope guard.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
