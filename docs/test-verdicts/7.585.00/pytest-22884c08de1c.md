---
item: 7.585.00
test: voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_fails
digest: d4ce7cc9e66b244072807eef2a12cd44537d2a328da9bf88914b21bc0cf4672b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

The route split's slice C2 (docs/multi-workspace.md, the cut-over's precondition (e4), question 10): after the close, an S3 object outside ws/ is refused and kept.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_fails
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Puts back the old message, which names only the freeze and not the mark. In the scratch tree:

```diff
--- a/voc-datalake/lambda/briefing/handler.py
+++ b/voc-datalake/lambda/briefing/handler.py
@@ -129,1 +129,1 @@
-        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
+        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")  # voc-eval2 break
```

## Red

```
________ test_a_tick_without_the_workspaces_table_cannot_tell_and_fails ________
<scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py:95: in test_a_tick_without_the_workspaces_table_cannot_tell_and_fails
    with pytest.raises(RuntimeError, match="migration's freeze or the mark cannot be read"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: Regex pattern did not match.
E     Expected regex: "migration's freeze or the mark cannot be read"
E     Actual message: "WORKSPACES_TABLE is not configured: the migration's freeze cannot be read"
FAILED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_fails
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/briefing/test/test_dispatch_freeze.py::test_a_tick_without_the_workspaces_table_cannot_tell_and_fails
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (puts back the old message, which names only the freeze and not the mark.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `pytest.raises(RuntimeError, match="migration's freeze or the mark cannot be read")` fails because the regex does not match.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
