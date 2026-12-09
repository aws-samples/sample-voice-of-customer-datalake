---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
digest: 036b662c48958ba9dfcefb2abdc59b98d48d22435e06c37a47e6a5047c99e14e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B3c-1 (voc-mp-g's B3 design, ~/reports/voc-mp-g-b3-design.md, Q1 and Q3 as recommended; on 7.513.00): the board routes' public way into a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `if names_a_workspace(event) or names_a_board_page(event):` became `if names_a_workspace(event):  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -237,7 +237,7 @@
     not, reads the same 400, which says nothing of the workspace, and the route stays pending in the cross-workspace
     suite (it resolves none) until B2b-4 moves it. A public board page's ``X-Board-Workspace`` names one too
     (7.514.00), so it gets the same 400, never the deployment's Promote."""
-    if names_a_workspace(event) or names_a_board_page(event):
+    if names_a_workspace(event):  # voc-eval3 break
         raise ValidationError(NOT_IN_WORKSPACE_YET, code=NOT_PER_WORKSPACE_YET_CODE)
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____ test_promote_refuses_the_public_header_as_it_refuses_the_member_one ______
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:198: in test_promote_refuses_the_public_header_as_it_refuses_the_member_one
    assert (status, body['error']) == (400, NOT_IN_WORKSPACE_YET)
E   assert (500, 'Could ...lease retry.') == (400, "Promot...articipants.")
E     
E     At index 0 diff: 500 != 400
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_promote_refuses_the_public_header_as_it_refuses_the_member_one
========================= 1 failed, 27 passed in 4.25s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.70s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py .   [100%]

============================== 1 passed in 0.72s ===============================
```

## Reasons

Promote still acts only on the deployment's requests: the public header is its 400 (the one a member header to default gets), never the deployment's run, for the deployment's admin too. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
