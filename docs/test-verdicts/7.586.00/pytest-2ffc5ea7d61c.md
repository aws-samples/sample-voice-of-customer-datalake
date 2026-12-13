---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The standing freeze row is read as gone, so the intake treats the deployment as moved while frozen. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -68,1 +68,1 @@
-    return bool(response.get('Item'))
+    return False  # voc-eval2 break
```

## Red

```
_ test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default] _
<scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py:243: in test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before
    assert 'workspace_id' not in message
E   assert 'workspace_id' not in {'id': 'em_02ef8598611a6cf417a0d1067030b147', 'source_platform': 'email_intake', 'text': 'Hello,\n\nThe checkout fails...my card. It says "card declined"\nalthough the card works everywhere else.', 'created_at': '2026-03-02T09:00:00Z', ...}
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default]
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default]
============================== 1 passed in 0.67s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (the standing freeze row is read as gone, so the intake treats the deployment as moved while frozen.).
- **real_path**: it drives the product's own code (migration_freeze.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert 'workspace_id' not in message` fails because the message is stamped with default.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
