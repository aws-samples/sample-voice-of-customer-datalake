---
item: 7.172.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
digest: 00ecbfe8277d09590a6b628c98f7f2c625fa7a97866e25bd0d57bf8645d67b7a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 2038bc33e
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

A fix: the prioritization page offered the scoring setup's editor and a row's delete by the deployment's admins group, while both routes accept by `_require_board_admin` (the deployment's admin, or a workspace's admin in that workspace). The board's read now answers `board_admin` from that same gate (`is_board_admin`), and the page follows it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The board's read answers no one as its admin (`board_admin` false whatever `_require_board_admin` would say).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4445,7 +4445,7 @@
         'axes': axes_mod.wire_axes(setup['axes']),
         'config_version': setup['config_version'],
         # Whether this caller administers the board (``is_board_admin``, the setup save's and the row delete's gate).
-        'board_admin': is_board_admin(),
+        'board_admin': False,
     }
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py F            [100%]
voc-datalake/lambda/api/test/test_board_routes_workspace.py:257: in test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts
E   AssertionError: the workspace admin, outside the admins group
E   assert False is True
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

## Reasons

- **Tests the item.** The board must offer the setup's editor to a workspace admin outside the admins group, whose save the route accepts: `board_admin` true, and the save 200.
- **Real path.** The projects API's board routes run end to end through the seam and the gate over moto tables, the store edge; `RESOLVE` is turned on by the fixture.
- **Not a tautology.** The roles and the expected answers are literals of the test's parameters; the board's answer and the route's status are read from the API.
- **Fails on the break.** With `board_admin` false, the board hides the editor from an admin whose save would land (line 236).
- **Stable.** Green 3/3 after the restore (and its file, 53 passed, before the break); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/220 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 8aeb3bca, at 2c21dbb4c): its file or one it imports changed (the projects' switch: the request scope and its fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.172.00, for its own evaluator (voc-eval3), at our split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.172.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.172.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
