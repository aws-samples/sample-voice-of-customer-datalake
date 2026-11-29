---
item: 7.172.00
test: voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
digest: b58b1dbb153a03d0e78546e646150348bfb277b9c19f818956e2ff292351b6cb
verdict: ACCEPT
evaluator: voc-eval/52
author: voc-mp-c/author
sha: 15c51a36e
tree: 8de516ac799da4850ede44aad4e732b7b3926611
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
@@ -4288,7 +4288,7 @@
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
voc-datalake/lambda/api/test/test_board_routes_workspace.py:236: in test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts
E   AssertionError: the workspace admin, outside the admins group
E   assert False is True
FAILED voc-datalake/lambda/api/test/test_board_routes_workspace.py::test_the_board_offers_the_setup_editor_exactly_to_whom_its_save_accepts[ws-admin-outside-admins]
========================= 1 failed, 1 warning in 0.91s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_board_routes_workspace.py .            [100%]
========================= 1 passed, 1 warning in 1.00s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The board must offer the setup's editor to a workspace admin outside the admins group, whose save the route accepts: `board_admin` true, and the save 200.
- **Real path.** The projects API's board routes run end to end through the seam and the gate over moto tables, the store edge; `RESOLVE` is turned on by the fixture.
- **Not a tautology.** The roles and the expected answers are literals of the test's parameters; the board's answer and the route's status are read from the API.
- **Fails on the break.** With `board_admin` false, the board hides the editor from an admin whose save would land (line 236).
- **Stable.** Green 3/3 after the restore (and its file, 53 passed, before the break); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
