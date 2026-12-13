---
item: 7.585.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails
digest: cc34c336180fe7bfa141ec0faec4c72e21e5eded6cbb5bc4dedbd7d7aec40577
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Puts back the scanner's old message, which names only the freeze and not the mark. In the scratch tree:

```diff
--- a/voc-datalake/lambda/memory/scanner/handler.py
+++ b/voc-datalake/lambda/memory/scanner/handler.py
@@ -254,1 +254,1 @@
-        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze or the mark cannot be read")
+        raise RuntimeError("WORKSPACES_TABLE is not configured: the migration's freeze cannot be read")  # voc-eval2 break
```

## Red

```
______ test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails _______
<scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py:150: in test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails
    with pytest.raises(RuntimeError, match="migration's freeze or the mark cannot be read"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: Regex pattern did not match.
E     Expected regex: "migration's freeze or the mark cannot be read"
E     Actual message: "WORKSPACES_TABLE is not configured: the migration's freeze cannot be read"
FAILED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails
============================== 1 failed in 0.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/memory/test/test_freeze_skips.py::test_a_scanner_without_the_workspaces_table_cannot_tell_and_fails
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.29s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (puts back the scanner's old message, which names only the freeze and not the mark.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `pytest.raises(RuntimeError, match="migration's freeze or the mark cannot be read")` fails because the regex does not match.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
