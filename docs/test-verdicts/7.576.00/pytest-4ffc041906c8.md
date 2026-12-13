---
item: 7.576.00
test: voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read
digest: 373a0e8e2b7e576a82031bdf3857290c3e10560123d339a40615ed872ebca4bb
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 8bd0371ccd1b2d2b7e3ab17291ca82a846992dc3
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.575.00's fix (7.576.00, voc-mp-d; the route split's slices A and B, docs/multi-workspace.md (e4)): a malformed cut-over mark whose log raises never changes the answer nor opens a write (the cache keeps the move, then logs through a closed path); a default shared stores' write while the move cannot be told is the retryable 503; the chat stream logs and counts a malformed mark once per container, as the server does.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (018f9f964, 1538fac19), the gate's own pinned command. The author's tree was not edited.

## Break

The cache's malformed-mark log goes back to the raising _logged (the old text), so a log that fails raises out of FreezeCache.state and move_state turns into None. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -312,2 +312,2 @@
-            self._malformed_counted = _logged_closed(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable',
-                                                     error_type='MalformedMark')
+            _logged(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable', error_type='MalformedMark')  # voc-eval2 break
+            self._malformed_counted = True  # voc-eval2 break
```

## Red

```
_ test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read _
<scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py:243: in test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read
    assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)
E   assert None == FreezeState(frozen=False, marked=None, guarded=None, moved=True, failure=None)
E    +  where None = <function move_state at 0xe0d81086ca90>()
E    +    where <function move_state at 0xe0d81086ca90> = deployment_freeze.move_state
E    +  and   FreezeState(frozen=False, marked=None, guarded=None, moved=True, failure=None) = FreezeState(frozen=False, marked=None, moved=True)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_deployment_freeze.py::test_a_malformed_marks_log_that_raises_never_changes_the_answer_and_counts_at_the_next_read
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **tests_item**: the test pins one of the fix's rules, the one the break above breaks (the cache's malformed-mark log goes back to the raising _logged (the old text), so a log that fails raises out of FreezeCache.state and move_state turns into None.).
- **real_path**: it drives the product's own code (deployment_freeze.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above (the fix's own change put back) it fails at its own assertion: `assert deployment_freeze.move_state() == FreezeState(frozen=False, marked=None, moved=True)` fails: the first patched _logged raises RuntimeError inside FREEZE.state(), move_state catches it and returns None.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 8bd0371c at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
