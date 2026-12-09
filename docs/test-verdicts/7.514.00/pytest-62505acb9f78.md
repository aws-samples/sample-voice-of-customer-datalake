---
item: 7.514.00
test: voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_search_and_the_insights_read_the_slugs_workspace_alone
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_search_and_the_insights_read_the_slugs_workspace_alone
```

## Break

In `voc-datalake/lambda/shared/feature_boards_access.py`, `return scope_for(viewer, workspace, seeds=False,` became `return scope_for(viewer, None, seeds=False,  # voc-eval3 break`. In my scratch tree at train 37's landing commit (16f6402a9, voc-mp-work's HEAD: the frozen a4ac625fb with voc-lead's landing fix); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -192,7 +192,7 @@
         raise NotFoundError(BOARD_NOT_FOUND)
     if event.get('httpMethod') != 'GET':  # every board read is a GET route
         raise ValidationError(NOT_ON_PUBLIC_BOARD_YET, code=NOT_PER_WORKSPACE_YET_CODE)
-    return scope_for(viewer, workspace, seeds=False,
+    return scope_for(viewer, None, seeds=False,  # voc-eval3 break
                      workspace_slug=request_header(event, BOARD_WORKSPACE_HEADER) or '')
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_______ test_the_search_and_the_insights_read_the_slugs_workspace_alone ________
voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py:172: in test_the_search_and_the_insights_read_the_slugs_workspace_alone
    assert [item.get('title') for item in found['items']] == [f'{A_MARK} offline mode']
E   AssertionError: assert [] == ['alderbrook offline mode']
E     
E     Right contains one more item: 'alderbrook offline mode'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_public_workspace.py::test_the_search_and_the_insights_read_the_slugs_workspace_alone
========================= 3 failed, 25 passed in 4.63s =========================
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

The two reads every board route module serves: A's open board's request, never the deployment's or B's. Real path: the engagement API through its handler (the boards' routes, shared/feature_boards_access.py and shared/workspace_routing.py's slug guard) over moto's tables with the cross-workspace suite's two seeded workspaces; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged by another evaluator on the helper's own patch; these breaks are mine, written here on the carried code.
