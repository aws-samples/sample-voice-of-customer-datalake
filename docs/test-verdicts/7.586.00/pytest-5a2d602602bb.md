---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A mark that routes nowhere is logged as a generic failure, not the fixed line naming the operator's step. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -227,1 +227,1 @@
-            logger.error(UNROUTABLE_LINE)  # noqa: TRY400 — one fixed line is the whole cause; a traceback adds nothing
+            logger.exception('Email intake failed; SQS will retry')  # voc-eval2 break
```

## Red

```
__________ test_a_mark_that_routes_nowhere_is_logged_with_what_to_do ___________
<scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py:269: in test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
    logger.error.assert_called_once_with(handler.UNROUTABLE_LINE)
E   AssertionError: Expected 'error' to be called once. Called 0 times.
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
============================== 1 passed in 0.86s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (a mark that routes nowhere is logged as a generic failure, not the fixed line naming the operator's step.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The kept-on-queue helper passes, then `logger.error.assert_called_once_with(handler.UNROUTABLE_LINE)` fails because logger.error is never called.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
