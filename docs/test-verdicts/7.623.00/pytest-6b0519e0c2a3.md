---
item: 7.623.00
test: voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_every_allowed_use_is_still_there
digest: edbffba5dc874eac64cb45b73848dcd71f4a8f561012ce5a803ad057acb2c727
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e
sha: 956c28fc7da744168f48f4d877bf66b90526081d
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The pickers' API, the model resolution and every model call read 7.618.00's model check: the lists hold only the models the deployment can call, and the data path is never refused by the check, only…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_every_allowed_use_is_still_there
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (b737a8ada with voc-mp-e's S2a hand-over 12 and voc-lead's 07:12 lines applied, unstaged) at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (tree febaa49f), the gate's own pinned command. The author's tree was not edited.

## Break

A data-path request with content blocks goes to one model only and no longer walks past a model gone at Bedrock. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/converse.py
+++ b/voc-datalake/lambda/shared/converse.py
@@ -486,2 +486,2 @@
-    if never_refused:
-        return run_on_data_path(surface, send, primary=model_id)[1]
+    if never_refused:
+        return send(model_id or resolved_model_id(surface))
```

## Red

```
____________________ test_every_allowed_use_is_still_there _____________________
<scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py:229: in test_every_allowed_use_is_still_there
    assert ALLOWED - _all_uses() == set()  # (a stale entry would let a new caller in under its name)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert frozenset({('..._data_path')}) == set()
E     
E     Extra items in the left set:
E     ('lambda/shared/converse.py', 'converse_blocks', 'run_on_data_path')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_every_allowed_use_is_still_there
============================== 1 failed in 6.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_check_data_path_callers.py::test_every_allowed_use_is_still_there
============================== 1 passed in 6.08s ===============================
```

```
============================== 1 passed in 6.10s ===============================
```

```
============================== 1 passed in 6.03s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.623.00 (S2a: the pickers, the model resolution and every model call read the model check)'s rules, the one the break above breaks (a data-path request with content blocks goes to one model only and no longer walks past a model gone at Bedrock).
- **real_path**: it drives the product's own code (converse.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8e1f81c1 at 956c28fc7da744168f48f4d877bf66b90526081d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
