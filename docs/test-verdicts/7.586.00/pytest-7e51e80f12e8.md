---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
digest: 02de89c868e0e8320b646ee4c5ace7a7cd478308f291f96f202e0d7815a1bab0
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

The route split's slice C3 (docs/multi-workspace.md, the cut-over's precondition (e4), question 9): after the close, email to the deployment's aliases is default's.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The size check counts an oversized email on the deployment's counters before the move is read. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -151,2 +151,4 @@
-    ctx = deployment_context(ctx)
-    size = int(ctx.s3.head_object(Bucket=ctx.bucket, Key=key).get('ContentLength', 0))
+    size = int(ctx.s3.head_object(Bucket=ctx.bucket, Key=key).get('ContentLength', 0))
+    if size > MAX_RAW_BYTES:  # voc-eval2 break
+        drop(ctx, 'too_large')  # voc-eval2 break
+    ctx = deployment_context(ctx)
```

## Red

```
___ test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters ___
<scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py:113: in test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
    assert _deployments_rows(aws) == []
E   AssertionError: assert ['stats'] == []
E     
E     Left contains one more item: 'stats'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
============================== 1 failed in 0.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (the size check counts an oversized email on the deployment's counters before the move is read.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: Default's dropped_too_large of 1 passes, then `assert _deployments_rows(aws) == []` fails with ['stats'].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
