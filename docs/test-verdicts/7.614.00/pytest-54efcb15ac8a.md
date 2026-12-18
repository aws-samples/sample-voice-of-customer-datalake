---
item: 7.614.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps
digest: 14b37257ba351bc238bbe4bc34ae7d6647efa84029e062e7cf1bb444b52986a3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.614.00 tree (227b080bb with its unstaged review patch, seed and version) at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (tree fac0c80e), the gate's own pinned command. The author's tree was not edited.

## Break

A kind left out of the export. In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -123,1 +123,1 @@
-SETTINGS_KINDS: Final = WORKSPACE_SETTINGS_KINDS
+SETTINGS_KINDS: Final = WORKSPACE_SETTINGS_KINDS[:-1]
```

## Red

```
______ test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps ______
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py:73: in test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps
    assert getattr(entities, 'SETTINGS_KINDS', None) == WORKSPACE_SETTINGS_KINDS
E   AssertionError: assert ('adoption', ..._system', ...) == ('adoption', ..._system', ...)
E     
E     Right contains one more item: 'sources'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_settings.py::test_the_kinds_exported_are_the_kinds_the_workspaces_delete_sweeps
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.614.00 (the erasure review's fixes; the workspace export's settings and Radar)'s rules, the one the break above breaks (a kind left out of the export).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison of the export's kinds with the delete's gets one short.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
