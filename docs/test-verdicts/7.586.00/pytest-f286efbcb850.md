---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once the move is read (moved or not), the deployment's context takes its empty inbox_local as the channel instead of the alias it was sent to. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -361,1 +361,1 @@
-    aliases = [ctx.inbox_local] if ctx.inbox_local else [a for a in delivered if a not in ctx.workspace_locals]
+    aliases = [ctx.inbox_local] if ctx.move_read else [a for a in delivered if a not in ctx.workspace_locals]  # voc-eval2 break
```

## Red

```
________ test_with_no_mark_an_alias_email_is_the_deployments_as_before _________
<scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py:252: in test_with_no_mark_an_alias_email_is_the_deployments_as_before
    assert message['source_channel'] == 'feedback'
E   AssertionError: assert '' == 'feedback'
E     
E     - feedback
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_with_no_mark_an_alias_email_is_the_deployments_as_before
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (once the move is read (moved or not), the deployment's context takes its empty inbox_local as the channel instead of the alias it was sent to.).
- **real_path**: it drives the product's own code (intake.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `'workspace_id' not in message` passes, then `assert message['source_channel'] == 'feedback'` fails with ''. Weak spot: I'm assuming nothing downstream rejects an empty channel; the schema only sets a max length.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
