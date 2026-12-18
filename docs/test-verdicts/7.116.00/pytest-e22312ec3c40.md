---
item: 7.116.00
test: voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]
digest: 2c6fb1a04ee7c7aaa55e8c23ff48463afc437847ca2c6b1f6752ce85c580aa50
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.
of the change (tree 0c65aa10 on 6df974e61, after 7.118.00 changed the helper suite it imports, `git show :PATH`), on Python 3.15.2. The author's tree was not edited.

## Break

A workspace's `_load` no longer refuses a caller who is not its member before the workspace row is read.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -261,10 +261,7 @@
     # Decision 2: a platform admin enters with full admin rights, a member with a lower role too (audited). The
     # token's group makes the caller a candidate; the live check decides (a revoked or disabled one is not).
     enters_as_platform_admin = elevation_candidate and role != 'admin' and confirm_platform_admin(event)
-    if role is None and not enters_as_platform_admin:
-        # Answered before the workspace row is read: a non-member costs the same one read whether or not the
-        # workspace exists, so neither the answer nor its timing confirms another team's workspace.
-        raise NotFoundError(NOT_FOUND)
+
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
============================== 1 failed in 2.13s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_decision_routes_workspace.py::test_another_workspaces_header_gets_the_404_of_no_workspace_before_any_read[create]
============================== 1 passed in 2.03s ===============================
```

```
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.07s ===============================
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
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.116.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.116.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.116.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
