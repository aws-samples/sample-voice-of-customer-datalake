---
item: 7.586.00
test: voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Once moved, default's own target is dropped even when no alias puts the email on the deployment's side. In the scratch tree:

```diff
--- a/voc-datalake/lambda/email_intake/intake.py
+++ b/voc-datalake/lambda/email_intake/intake.py
@@ -479,1 +479,1 @@
-    if deployment and moved is not None:
+    if moved is not None:  # voc-eval2 break
```

## Red

```
_ test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before __
<scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py:148: in test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before
    assert [(m.get('workspace_id'), m['source_channel']) for m in queued(aws)] == [(DEFAULT, 'default')]
E   AssertionError: assert [] == [('ws_01M9ARC...', 'default')]
E     
E     Right contains one more item: ('ws_01M9ARCS2EFQAKPB5HH2WG2Q6T', 'default')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_once_moved_an_email_to_defaults_own_address_alone_is_its_own_as_before
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C3's rules, the one the break above breaks (once moved, default's own target is dropped even when no alias puts the email on the deployment's side.).
- **real_path**: it drives the product's own code (intake.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert [(...) for m in queued(aws)] == [(DEFAULT, 'default')]` fails because nothing is queued (decided for no one).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
