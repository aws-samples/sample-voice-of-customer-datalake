---
item: 7.172.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
digest: bfcede38de111dcb6e3c2a64820c6cc04bc64f703d1e9144dc3cdfb23338a103
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

A fix: the prioritization page offered the scoring setup's editor and a row's delete by the deployment's admins group, while both routes accept by `_require_board_admin` (the deployment's admin, or a workspace's admin in that workspace). The board's read now answers `board_admin` from that same gate (`is_board_admin`), and the page follows it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (8de516ac, voc-mp-c), on Python 3.15.2, one test at a time. The author's tree was not edited. Recorded at 15c51a36e (origin, an ancestor of the author's HEAD); the break's file exists there.

## Break

The board's read answers no one as its admin (`board_admin` false whatever `_require_board_admin` would say).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -4300,7 +4300,7 @@
         'axes': axes_mod.wire_axes(setup['axes']),
         'config_version': setup['config_version'],
         # Whether this caller administers the board (``is_board_admin``, the setup save's and the row delete's gate).
-        'board_admin': is_board_admin(),
+        'board_admin': False,
     }
 
 
```

## Red

```
_ test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins] _
<scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py:236: in test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts
    assert board['board_admin'] is can, name
E   AssertionError: the workspace admin, outside the admins group
E   assert False is True
FAILED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **Tests the item.** The board must offer the setup's editor to a workspace admin outside the admins group, whose save the route accepts: `board_admin` true, and the save 200.
- **Real path.** The projects API's board routes run end to end through the seam and the gate over moto tables, the store edge; `RESOLVE` is turned on by the fixture.
- **Not a tautology.** The roles and the expected answers are literals of the test's parameters; the board's answer and the route's status are read from the API.
- **Fails on the break.** With `board_admin` false, the board hides the editor from an admin whose save would land (line 236).
- **Stable.** Green 3/3 after the restore (and its file, 53 passed, before the break); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
