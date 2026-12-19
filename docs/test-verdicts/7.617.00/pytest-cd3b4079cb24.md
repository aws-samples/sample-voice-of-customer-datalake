---
item: 7.617.00
test: voc-datalake/lambda/agents/test/test_run_reads_its_workspace.py::test_the_prototype_is_read_at_the_runs_own_key[workspace]
digest: dfe2eb95be2f2acdf1e6072068ab359687e754eff22854c2b45010724df77af3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/agents/test/test_run_reads_its_workspace.py::test_the_prototype_is_read_at_the_runs_own_key[workspace]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with every 7.617.00 hand-over through W1c v2 applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

A run reads the prototype at the deployment's key, not its own workspace's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/artifacts.py
+++ b/voc-datalake/lambda/agents/artifacts.py
@@ -78,1 +78,1 @@
-            key = prototype_s3_key(project_id, document_id, workspace=store.bound_scope())
+            key = prototype_s3_key(project_id, document_id, workspace=None)
```

## Red

```
__________ test_the_prototype_is_read_at_the_runs_own_key[workspace] ___________
<scratch>/voc-datalake/lambda/agents/test/test_run_reads_its_workspace.py:63: in test_the_prototype_is_read_at_the_runs_own_key
    assert s3.get_object.call_args.kwargs['Key'] == prototype_s3_key('proj_1', 'doc_1', workspace=bound)
E   AssertionError: assert 'prototypes/proj_1/doc_1.html' == 'ws/ws_01JD8X..._1/doc_1.html'
E     
E     - ws/ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA/prototypes/proj_1/doc_1.html
E     + prototypes/proj_1/doc_1.html
FAILED <scratch>/voc-datalake/lambda/agents/test/test_run_reads_its_workspace.py::test_the_prototype_is_read_at_the_runs_own_key[workspace]
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/test/test_run_reads_its_workspace.py::test_the_prototype_is_read_at_the_runs_own_key[workspace]
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (a run reads the prototype at the deployment's key, not its own workspace's).
- **real_path**: it drives the product's own code (artifacts.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
