---
item: 7.585.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick]
digest: fa77d18aa62e2e46f6e8fc5061cbbdc492cbfb4629ec1b56ff731d78ec28a9e3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A workspace's run also reads the freeze (and possibly the mark), when only deployment-wide runs should. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -300,1 +300,1 @@
-    elif scope is None and _deployment_frozen() == "moved":
+    elif (scope is None or True) and _deployment_frozen() == "moved":  # voc-eval2 break
```

## Red

```
_ test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick] _
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:212: in test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before
    workspaces.get_item.assert_not_called()
E   AssertionError: Expected 'get_item' to not have been called. Called 1 times.
E   Calls: [call(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}, ConsistentRead=True, ProjectionExpression='pk, sk')].
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick]
============================== 1 failed in 0.11s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_a_workspaces_run_reads_neither_the_freeze_nor_the_mark_and_runs_as_before[workspace-tick]
============================== 1 passed in 0.08s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (a workspace's run also reads the freeze (and possibly the mark), when only deployment-wide runs should.).
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `workspaces.get_item.assert_not_called()` fails: the freeze row is read, answers 'frozen' (not moved), so the run still returns success first.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
