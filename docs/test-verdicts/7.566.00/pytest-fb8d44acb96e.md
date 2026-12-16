---
item: 7.566.00
test: voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_group_has_its_own_sentence
digest: a6fdefe8e5011306e8151d0e7a453fce2cf1065279b354452a8617e8e38643c4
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

The route split, slice A (7.580.00, landed as 7.566.00; voc-mp-d, M3-2's precondition (e4)): after the cut-over's move,
a moved route naming no workspace answers a non-retryable 409 `workspace_required`, the shared routes stay allowed, and
each route's placement is one table line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_group_has_its_own_sentence
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 51 tree (724b6aa1f), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The members group's moved_into_default sentence tells the caller to open a workspace first, which a route that ignores the header cannot be helped by. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze_routes.py b/voc-datalake/lambda/shared/deployment_freeze_routes.py
--- a/voc-datalake/lambda/shared/deployment_freeze_routes.py
+++ b/voc-datalake/lambda/shared/deployment_freeze_routes.py
@@ -427,8 +427,8 @@
 #: The sentences of ``moved_into_default`` (shared/deployment_freeze.py), by group: what is true and what to do.
 REQUESTS_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace, and Promote is not open '
                                  'there yet: it comes back in a later release.')
-MEMBERS_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace: add people and change their '
-                                "roles in the workspace's Members settings.")
+MEMBERS_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace: open a workspace first, '
+                                "then add people in its Members settings.")
 ENGINEERING_MOVED_MESSAGE: Final = ('This deployment has moved into its default workspace, and the engineering agents '
                                     'are not open there yet: they come back in a later release.')
 #: Once the engineering scope is default's id (3g3-c slice 3a): the engineering agents are default's, so a request
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py F             [100%]
voc-datalake/lambda/api/test/test_route_split_inventory.py:194: in test_every_moved_even_group_has_its_own_sentence
E   AssertionError: ('users_handler.py', 'POST /users')
E   assert 'open a workspace' not in 'This deploy...rs settings.'
E     
E     'open a workspace' is contained here:
E       orkspace: open a workspace first, then add people in its Members settings.
E     ?           ++++++++++++++++
FAILED voc-datalake/lambda/api/test/test_route_split_inventory.py::test_every_moved_even_group_has_its_own_sentence
========================= 1 failed, 1 warning in 0.53s =========================
```

## Green

After `deployment_freeze_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_route_split_inventory.py .             [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: Every moved-even placement has a message, none says 'open a workspace', and moved_message gives it.
- **real_path**: the route split's own placement and its request handling (the moved and shared routes' tables and the 409 answer), through each Lambda's own app or handler.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
