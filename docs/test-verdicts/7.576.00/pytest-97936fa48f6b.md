---
item: 7.576.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
digest: 3529cb201bfdc0e528bc5320c85dee9885a339cc8dc9bc8343e594372f0c852c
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

7.575.00's fix (7.576.00, voc-mp-d; the route split's slices A and B, docs/multi-workspace.md (e4)): a malformed cut-over mark whose log raises never changes the answer nor opens a write (the cache keeps the move, then logs through a closed path); a default shared stores' write while the move cannot be told is the retryable 503; the chat stream logs and counts a malformed mark once per container, as the server does.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (018f9f964, 1538fac19), the gate's own pinned command. The author's tree was not edited.

## Break

The malformed mark's failing log raises out of the cache again, so the write's freeze read fails closed instead of keeping the moved answer. In the scratch tree:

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
_ test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing _
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:242: in test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
    assert closed.call('PUT', '/settings/brand', ws=None, body={'brand_name': 'After'}) == (409, REQUIRED)
E   AssertionError: assert (503, {'succe...y_after': 60}) == (409, {'succe...pace first.'})
E     
E     At index 0 diff: 503 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
============================== 1 failed in 1.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
============================== 1 passed in 1.31s ===============================
```

```
============================== 1 passed in 1.90s ===============================
```

```
============================== 1 passed in 1.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of the fix's rules, the one the break above breaks (the malformed mark's failing log raises out of the cache again, so the write's freeze read fails closed instead of keeping the moved answer.).
- **real_path**: it drives the product's own code (deployment_freeze.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above (the fix's own change put back) it fails at its own assertion: `assert closed.call('PUT', '/settings/brand', ...) == (409, REQUIRED)` fails on the first pass: FREEZE.state() raises RuntimeError, _state catches it and returns the retryable 503 (deployment_moving), not the move's 409.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
