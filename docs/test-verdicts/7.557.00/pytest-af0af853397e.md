---
item: 7.557.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
digest: b0f1980807963ce78a727f594938c12f3e87aa011c06ccbaaecbd96ec8d4de30
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's feedback boards take writes (7.557.00, voc-mp-g, the owner's F3 (a) and viewers (a)): a member or a viewer files and +1s in the workspace, an admitted visitor of an open board on its public page files and +1s there alone, never in another workspace or on a board its audience hides; exactly five writes opt in to the public page.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
```

Every run below is this command, run from the root of a scratch tree checked out at 7bbe541a2 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

DELETE …/supports/<support_id> no longer opts in to public_write, so a public board page's visitor cannot remove their own +1 (the 400 NOT_ON_PUBLIC_BOARD). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -357,1 +357,1 @@
-    scope = _scope(write=True, public_write=True)  # a public board page's visitor may remove their own
+    scope = _scope(write=True)
```

## Red

```
______ test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write _______
<scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:483: in test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
    assert sorted(routes) == sorted([
E   AssertionError: assert [('post', '/f...support_id>')] == [('delete', '...support_id>')]
E     
E     At index 0 diff: ('post', '/feature-requests') != ('delete', '/feature-requests/<request_id>/supports/<support_id>')
E     Right contains one more item: ('put', '/feature-requests/<request_id>/supports/<support_id>')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
============================== 1 failed in 2.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_visitors_five_writes_are_the_routes_that_opt_in_to_write
============================== 1 passed in 1.76s ===============================
```

```
============================== 1 passed in 1.81s ===============================
```

```
============================== 1 passed in 2.12s ===============================
```

## Reasons

- **tests_item**: The routes that opt in to public_write across the board modules are exactly the five visitor writes, and no helper opts in (strays == {}).
- **real_path**: the feedback boards' own routes (`lambda/shared/feature_requests_routes.py`, `feature_boards_access.py`) through their Lambda's app, on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
