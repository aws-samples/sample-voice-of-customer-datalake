---
item: 7.116.00
test: voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]
digest: 02ac370f87f9da97c2d2a88f8ee9745674e6cb9ed8b8c9edc6889e2ae4653110
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's decision create and edit take the request's workspace through 7.103.00's seam (3h-S3c part 1): with the seam on, a workspace's decision and the evidence it cites live in that workspace's project only, another workspace's member and a non-member get the one 404 before any read, and Pursue stays refused in a workspace under 3h-S8. With the seam off, as in every deployment until the flip, nothing changes: a decision is the deployment's whatever the header names.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]'
```

Every run below is this command, run from the root of a scratch tree whose files were written from the staged blobs
of the change (tree 0c65aa10 on 6df974e61, after 7.118.00 changed the helper suite it imports, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

A workspace's `_load` no longer refuses a caller who is not its member before the workspace row is read.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -219,10 +219,6 @@
     # Decision 2: a platform admin enters with full admin rights, a member with a lower role too (audited). The
     # token's group makes the caller a candidate; the live check decides (a revoked or disabled one is not).
     enters_as_platform_admin = platform_admin and role != 'admin' and confirm_platform_admin(event)
-    if role is None and not enters_as_platform_admin:
-        # Answered before the workspace row is read: a non-member costs the same one read whether or not the
-        # workspace exists, so neither the answer nor its timing confirms another team's workspace.
-        raise NotFoundError(NOT_FOUND)
     meta = consistent_row(table, ws_key(ws), 'META', META_READ_ATTRIBUTES)
     if meta.get('status') != ACTIVE:
         raise NotFoundError(NOT_FOUND)
```

## Red

```
_ test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create] _
<scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py:120: in test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read
    _assert_the_404_of_no_workspace_before_any_read(world, name, ED, WS_B)
<scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py:112: in _assert_the_404_of_no_workspace_before_any_read
    assert refused == nowhere
E   AssertionError: assert (404, {'succe...t not found'}) == (404, {'succe...e not found'})
E     
E     At index 1 diff: {'success': False, 'error': 'Project not found'} != {'success': False, 'error': 'Workspace not found'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **Tests the item.** A's editor naming B, where they are no member, must get exactly the answer of a workspace id
  that names no workspace (`Workspace not found`), with the gate's read and every decision-store entry point
  patched to fail, and nothing written.
- **Fails on the break.** Let past the membership check, the request is answered by the project gate instead
  ("Project not found"), not the one 404: the test's helper assertion at line 112, called from line 120.
- **Real path.** `projects_handler`'s routes run end to end through the seam, the workspace resolver and the
  project gate over a moto table (the store edge), the identity provider a test double; the seam's `RESOLVE` is
  turned on by the fixture (off in the seam-off case), as the flip will.
- **Not a tautology.** Statuses, error texts and keys are literals or rows read back from the table, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and the whole file, 18 passed, before the breaks); moto, no clock or
  sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded.** Moved to 328e8c631 (tree ab7912ea) when this release was carried onto origin: its test file, the suite it imports and every product file of the break are byte-identical to the tree judged (0c65aa10), so the break, the red and the greens above stand.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
