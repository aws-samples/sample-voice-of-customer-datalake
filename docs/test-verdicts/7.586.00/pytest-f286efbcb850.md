---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once the move is read (moved or not), the deployment's context takes its empty inbox_local as the channel instead of the alias it was sent to. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/email_intake/intake.py b/voc-datalake/lambda/email_intake/intake.py
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -368,7 +368,7 @@
     # was delivered to, E3)
     delivered = (ctx.delivered_locals if ctx.delivered_locals is not None
                  else mime.recipient_aliases(parsed.message, ctx.inbox_domain))
-    aliases = [ctx.inbox_local] if ctx.inbox_local else [a for a in delivered if a not in ctx.workspace_locals]
+    aliases = [ctx.inbox_local] if ctx.move_read else [a for a in delivered if a not in ctx.workspace_locals]  # voc-eval2 break
     channel, feedback_type = compose.channel_and_type(aliases, text_cleanup.subject_tags(parsed.subject))
     attachments_key = _archive(ctx, key, prepared.item_id)
     item = compose.EmailItem(
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py F         [100%]
voc-datalake/lambda/email_intake/test/test_deployment_moved.py:247: in test_with_no_mark_an_alias_email_is_the_deployments_as_before
E   AssertionError: assert '' == 'feedback'
E     
E     - feedback
FAILED voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `intake.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_deployment_moved.py .         [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (once the move is read (moved or not), the deployment's context takes its empty inbox_local as the channel instead of the alias it was sent to.).
- **real_path**: it drives the product's own code (intake.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `'workspace_id' not in message` passes, then `assert message['source_channel'] == 'feedback'` fails with ''. Weak spot: I'm assuming nothing downstream rejects an empty channel; the schema only sets a max length.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e), for its own evaluator, voc-eval2: train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 53ac56bdd, tree 156bc207): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
