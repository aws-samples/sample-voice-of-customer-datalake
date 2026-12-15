---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
digest: 23e9289575765dd39ffb7597811a2c635a18287422972727d0954f4308ba9504
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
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
diff --git a/voc-datalake/lambda/email_intake/handler.py b/voc-datalake/lambda/email_intake/handler.py
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -237,7 +237,7 @@
             done = _handle_record(ctx, record)
         except Unroutable:
             # (7.586.00) the move gives the deployment's mail nowhere to go: kept, and the operator told what to do
-            logger.error(UNROUTABLE_LINE)  # noqa: TRY400 — one fixed line is the whole cause; a traceback adds nothing
+            logger.exception('Email intake failed; SQS will retry')  # voc-eval2 break
             done = False
         except WorkspacesTableMissing:
             logger.error(NO_TABLE_LINE)  # noqa: TRY400 — one fixed line is the whole cause; a traceback adds nothing
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py F         [100%]
voc-datalake/lambda/email_intake/test/test_deployment_moved.py:264: in test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
E   AssertionError: Expected 'error' to be called once. Called 0 times.
FAILED voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_that_routes_nowhere_is_logged_with_what_to_do
========================= 1 failed, 1 warning in 0.61s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (a mark that routes nowhere is logged as a generic failure, not the fixed line naming the operator's step.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: The kept-on-queue helper passes, then `logger.error.assert_called_once_with(handler.UNROUTABLE_LINE)` fails because logger.error is never called.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval2: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
