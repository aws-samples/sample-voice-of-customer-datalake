---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_or_default_that_routes_nowhere_raises_and_writes_nothing[malformed]
digest: 804eb27349da9d2926388d8b6482c73654dfdf9730b5d4c379ab1049d7ce55d0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_or_default_that_routes_nowhere_raises_and_writes_nothing[malformed]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

A mark that routes nowhere is read as not moved, so the email is decided for the deployment. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/email_intake/intake.py b/voc-datalake/lambda/email_intake/intake.py
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -472,7 +472,10 @@
         raise WorkspacesTableMissing
     if deployment_frozen(ctx.workspaces):
         raise MigrationFrozen
-    routed = route_marked(ctx.workspaces)
+    try:
+        routed = route_marked(ctx.workspaces)
+    except Unroutable:  # voc-eval2 break
+        routed = None  # voc-eval2 break
     if routed is None:
         return replace(ctx, move_read=True)
     return replace(ctx, state=ctx.state.in_workspace(routed.scope), routed=routed, move_read=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py F         [100%]
voc-datalake/lambda/email_intake/test/test_deployment_moved.py:170: in test_a_mark_or_default_that_routes_nowhere_raises_and_writes_nothing
E   Failed: DID NOT RAISE Unroutable
FAILED voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_a_mark_or_default_that_routes_nowhere_raises_and_writes_nothing[malformed]
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `intake.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (a mark that routes nowhere is read as not moved, so the email is decided for the deployment.).
- **real_path**: it drives the product's own code (intake.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `pytest.raises(Unroutable)` fails with DID NOT RAISE because the email is decided normally.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval2: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
