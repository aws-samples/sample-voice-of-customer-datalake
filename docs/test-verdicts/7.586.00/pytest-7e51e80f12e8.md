---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The size check counts an oversized email on the deployment's counters before the move is read. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/email_intake/handler.py b/voc-datalake/lambda/email_intake/handler.py
--- a/voc-datalake/lambda/email_intake/handler.py
+++ b/voc-datalake/lambda/email_intake/handler.py
@@ -154,8 +154,10 @@
     deployment moved, the deployment's part is default's (``deployment_context``, 7.586.00, read here once for the
     email and kept by ``process_email``), its drop here too; a mark that routes nowhere or cannot be read, or no
     ``WORKSPACES_TABLE`` (``WorkspacesTableMissing``), raises, so SQS brings the email back."""
+    size = int(ctx.s3.head_object(Bucket=ctx.bucket, Key=key).get('ContentLength', 0))
+    if size > MAX_RAW_BYTES:  # voc-eval2 break
+        drop(ctx, 'too_large')  # voc-eval2 break
     ctx = deployment_context(ctx)
-    size = int(ctx.s3.head_object(Bucket=ctx.bucket, Key=key).get('ContentLength', 0))
     if size > MAX_RAW_BYTES:
         return drop(ctx, 'too_large')
     raw = ctx.s3.get_object(Bucket=ctx.bucket, Key=key)['Body'].read()
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py F         [100%]
voc-datalake/lambda/email_intake/test/test_deployment_moved.py:114: in test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
E   AssertionError: assert ['stats'] == []
E     
E     Left contains one more item: 'stats'
E     Use -v to get more diff
FAILED voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_object_over_the_limit_is_counted_on_defaults_counters
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (the size check counts an oversized email on the deployment's counters before the move is read.).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: Default's dropped_too_large of 1 passes, then `assert _deployments_rows(aws) == []` fails with ['stats'].
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval2: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
