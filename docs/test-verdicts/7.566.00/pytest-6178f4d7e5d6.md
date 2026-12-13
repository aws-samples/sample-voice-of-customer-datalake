---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_says_the_deployment_moved[moved]
digest: f8564ece57c798a1fba7ccb90a53042e83a3ccfda8c48726fdc6575912966d20
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_says_the_deployment_moved[moved]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

GET /me/workspaces says the deployment moved only with the projects' switch on, not whatever the switch.

```diff
diff --git a/voc-datalake/lambda/api/workspaces_handler.py b/voc-datalake/lambda/api/workspaces_handler.py
--- a/voc-datalake/lambda/api/workspaces_handler.py
+++ b/voc-datalake/lambda/api/workspaces_handler.py
@@ -291,7 +291,7 @@
     # Said only with the switch on or once the deployment has moved into default (a mark row and no freeze: the
     # route split's 409 workspace_required), so a deployment before either answers as before (absent reads as no). A
     # mark that cannot be read says nothing (the writes themselves fail closed).
-    moved = deployment_freeze.deployment_moved() is True
+    moved = project_request_scope.RESOLVE and deployment_freeze.deployment_moved() is True  # voc-eval break
     # 3g3-c slice 3b: the engineering agents' workspace (default's, from M3's step 7 deploy), to a member of it, so the
     # web app names it on their calls (api/client.ts); absent before, or for anyone else.
     engineering = deployment_freeze_routes.engineering_workspace()
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py F                [100%]
voc-datalake/lambda/api/test/test_route_split_server.py:40: in test_my_workspaces_says_the_deployment_moved
E   AssertionError: assert (200, {'workspaces': []}) == (200, {'works...moved': True})
E     
E     At index 1 diff: {'workspaces': []} != {'workspaces': [], 'workspaces_required': True, 'deployment_moved': True}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_route_split_server.py::test_my_workspaces_says_the_deployment_moved[moved]
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `workspaces_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_server.py .                [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: After the move (switch off) the answer is (200, {workspaces: [], workspaces_required: True, deployment_moved: True}).
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 58 (at ad1817090 with its staged landing fix, tree 87e705c5): train 58 (7.582.00 to 7.591.00) moved the lines the earlier Break changed. The Break here is the same bug on the current lines; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
