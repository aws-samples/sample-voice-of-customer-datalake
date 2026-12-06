---
item: 7.381.00
test: voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
digest: 0da6e2dbee9a87c33c824ad3e996a6ad458fff07299b69cbbd30dd713159ab05
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, slice 3g3-c (c1) of the project plan: the hard cap and the setup guide become a workspace's own, behind the projects seam.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]'
```

## Break

In `lambda/shared/engineering_workspace.py`, `` made `('POST', '/agents/engineering/runs'),`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/engineering_workspace.py b/voc-datalake/lambda/shared/engineering_workspace.py
index 8c8281fe4..f1817d213 100644
--- a/voc-datalake/lambda/shared/engineering_workspace.py
+++ b/voc-datalake/lambda/shared/engineering_workspace.py
@@ -33,6 +33,7 @@ __all__ = ['engineering_scope', 'refuse_engineering_not_moved']
 MOVED: Final = frozenset({
     ('GET', '/agents/engineering/settings'), ('PUT', '/agents/engineering/settings'),
     ('GET', '/agents/engineering/setup'), ('PUT', '/agents/engineering/setup'),
+    ('POST', '/agents/engineering/runs'),
 })
 #: The engineering family's paths: every ``/agents/engineering/…`` route, the engineering flow templates and a flow's
 #: expansion (cross_workspace_pending.py names each route).
```

## Red

The test file run on this break; this test's section, red at its own assertion:

```
_ test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs] _
voc-datalake/lambda/api/test/test_engineering_settings_workspace.py:163: in test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs
    assert (status, answer.get('code')) == (409, NOT_MOVED_CODE)
E   AssertionError: assert (503, None) == (409, 'not_per_workspace_yet')
E     
E     At index 0 diff: 503 != 409
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_answers_409_inside_a_workspace_before_it_runs[POST /agents/engineering/runs]
======================== 2 failed, 72 passed in 10.99s =========================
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

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.67s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_engineering_settings_workspace.py .    [100%]

============================== 1 passed in 0.65s ===============================
```

## Reasons

A deployment admin starting an engineering run while naming workspace A must get 409 `not_per_workspace_yet` and nothing may be written: the run route has not moved, so acting would touch the deployment's engineering rows from inside a workspace. Real handler and middleware; the status and code are literals. Red on I4, which lets the route through. (Re-judged at train 13's frozen 93eddc019, after its two landing fixes: the same break, red again here.)
