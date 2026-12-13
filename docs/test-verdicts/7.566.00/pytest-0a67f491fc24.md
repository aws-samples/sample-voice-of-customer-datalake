---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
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

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

An erasure by email is refused past the move like any other field. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -2964,7 +2964,7 @@
     """Refuse (409 ``moved_into_default``) a deployment erasure by a field other than ``email`` once the deployment has
     moved, and answer the retryable 503 while that cannot be told: only an erasure by email reaches every workspace
     (shared/retention.py ``reaches_workspaces``); any other would fail in the worker. Nothing read for email."""
-    if not isinstance(field, str) or reaches_workspaces(field):
+    if not isinstance(field, str):
         return
     moved = deployment_freeze.deployment_moved(reason='write')
     if moved is None:
```

## Red

```
__________ test_a_deployment_erasure_by_email_goes_on_after_the_move ___________
<scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py:192: in test_a_deployment_erasure_by_email_goes_on_after_the_move
    assert status == 202, answer
E   AssertionError: {'success': False, 'error': 'This deployment has moved into its default workspace: start an erasure by author, source ...id, and one started here before keeps its record); an erasure by email still runs here.', 'code': 'moved_into_default'}
E   assert 409 == 202
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
============================== 1 failed in 0.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_after_the_close.py::test_a_deployment_erasure_by_email_goes_on_after_the_move
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: A deployment erasure by email answers 202 and invokes the worker once.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19): 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 1538fac19 as 7.566.00, taken for voc-eval/248 (voc-lead's 18:29, which gave the evaluators 7.576.00's moved entries): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
