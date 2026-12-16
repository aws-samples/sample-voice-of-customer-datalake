---
item: 7.576.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
digest: 4105c2842b9dd5d1da3ac36ba881477e7db5b449aadc87b98dea1e6d0dc8db8e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -309,8 +309,8 @@
         if value.moved and value.marked is None and not self._malformed_counted:
             # A malformed mark: the answer kept first, then logged and counted once; a log that fails is logged
             # itself and never changes the answer (no raise), and the next fresh read tries the count again.
-            self._malformed_counted = _logged_closed(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable',
-                                                     error_type='MalformedMark')
+            _logged(_MARK_MALFORMED, metric='DeploymentFreezeUnreadable', error_type='MalformedMark')  # voc-eval2 break
+            self._malformed_counted = True  # voc-eval2 break
         return value
 
     def _moved(self) -> tuple[bool | None, str | None, str | None]:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py F       [100%]
voc-datalake/lambda/api/test/test_route_split_after_the_close.py:242: in test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
E   AssertionError: assert (503, {'succe...y_after': 60}) == (409, {'succe...pace first.'})
E     
E     At index 0 diff: 503 != 409
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_with_a_malformed_mark_and_a_log_that_always_fails_a_write_is_the_409_and_writes_nothing
========================= 1 failed, 1 warning in 1.71s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_after_the_close.py .       [100%]
========================= 1 passed, 1 warning in 1.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
