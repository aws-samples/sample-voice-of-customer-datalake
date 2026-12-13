---
item: 7.585.00
test: voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty]
digest: fa77d18aa62e2e46f6e8fc5061cbbdc492cbfb4629ec1b56ff731d78ec28a9e3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

While frozen, a deployment-wide run that is not the tick is refused instead of running as before. In the scratch tree:

```diff
--- a/voc-datalake/plugins/_shared/base_ingestor.py
+++ b/voc-datalake/plugins/_shared/base_ingestor.py
@@ -300,1 +300,1 @@
-    elif scope is None and _deployment_frozen() == "moved":
+    elif scope is None and _deployment_frozen() in ("moved", "frozen"):  # voc-eval2 break
```

## Red

```
_ test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty] _
<scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py:276: in test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read
    assert base_ingestor.run_in_workspace(event, run) == {'status': 'success'}
E   AssertionError: assert {'status': 'r...oyment_moved'} == {'status': 'success'}
E     
E     Differing items:
E     {'status': 'refused'} != {'status': 'success'}
E     Left contains 1 more item:
E     {'reason': 'deployment_moved'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty]
============================== 1 failed in 0.20s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/plugins/_shared/test/test_base_ingestor_freeze.py::test_while_frozen_a_deployment_wide_run_runs_as_before_and_the_mark_is_not_read[upload-or-empty]
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.08s ===============================
```

## Reasons

- **tests_item**: the test pins one of slice C2's rules, the one the break above breaks (while frozen, a deployment-wide run that is not the tick is refused instead of running as before.).
- **real_path**: it drives the product's own code (base_ingestor.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert base_ingestor.run_in_workspace(event, run) == {'status': 'success'}` fails because the result is the deployment_moved refusal.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
