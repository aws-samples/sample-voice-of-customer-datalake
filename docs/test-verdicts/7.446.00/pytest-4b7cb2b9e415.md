---
item: 7.446.00
test: voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded
digest: 006403bf4b390c35f8d4956a14796e94e74ebca7d729ee8e62d07956c61e95cf
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B1 of 5 (voc-mp-g's design, voc-lead.md 21:15): the boards' store takes a workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded
```

## Break

In `voc-datalake/lambda/shared/feature_boards_store.py`, `return {'pk': scoped_pk(workspace, SEEDED_MARKER_KEY['pk']), 'sk': SEEDED_MARKER_KEY['sk']}` became `return {'pk': scoped_pk(None, SEEDED_MARKER_KEY['pk']), 'sk': SEEDED_MARKER_KEY['sk']}  # voc-eval3 break`. In my scratch tree at train 27's frozen sha (a38210c7d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_store.py b/voc-datalake/lambda/shared/feature_boards_store.py
index a71a008f4..a8de252e9 100644
--- a/voc-datalake/lambda/shared/feature_boards_store.py
+++ b/voc-datalake/lambda/shared/feature_boards_store.py
@@ -90,7 +90,7 @@ def slug_key(slug: str, *, workspace: WorkspaceScope | None = None) -> dict[str,
 
 def seeded_marker_key(*, workspace: WorkspaceScope | None = None) -> dict[str, str]:
     """The seed's marker of a scope (``SEEDED_MARKER_KEY``: the deployment's, or under ``WS#{ws}#``)."""
-    return {'pk': scoped_pk(workspace, SEEDED_MARKER_KEY['pk']), 'sk': SEEDED_MARKER_KEY['sk']}
+    return {'pk': scoped_pk(None, SEEDED_MARKER_KEY['pk']), 'sk': SEEDED_MARKER_KEY['sk']}  # voc-eval3 break
 
 
 def boards_partition(*, workspace: WorkspaceScope | None = None) -> str:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
____ test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded ____
voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py:82: in test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded
    assert _pks(table) == {f'WS#{A.ws}#BOARD#brd_sales', f'WS#{A.ws}#SLUG#{boards.SEEDED_SLUG}',
E   AssertionError: assert {'BOARDS#SEED...ure-requests'} == {'WS#ws_01JC3...ure-requests'}
E     
E     Extra items in the left set:
E     'BOARDS#SEEDED'
E     Extra items in the right set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#BOARDS#SEEDED'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py::test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded
========================= 3 failed, 7 passed in 1.38s ==========================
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

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.91s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 0.86s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_feature_boards_workspace_keys.py .     [100%]

============================== 1 passed in 1.24s ===============================
```

## Reasons

`test_a_workspace_seeds_its_own_board_and_the_deployment_stays_unseeded`: as its name says. Real path: the boards' stores (shared/feature_boards_store.py, feature_requests_store.py, feature_boards_limits.py) over moto's table and its listing index; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (3 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 00:55 and 04:3x (12-08) lines in voc-lead.md) and run again here.
