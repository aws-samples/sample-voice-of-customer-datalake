---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_every_sampled_name_is_the_workspaces
digest: 5b0c598ecf9124cdb1118da03e6129a17aee580b444267af1ac142e5f51688c4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 1: the scope switch.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_every_sampled_name_is_the_workspaces
```

## Break

`agents_store.ISSUE_RUN_PK` fixed at `ISSUE_RUN#default`. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 326fd167d..07485c578 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1199,7 +1199,7 @@ class IssueClaimed(Exception):
 #: the engineering agents' scope (shared/engineering_scope.py, as engineering/connectors/identity.py WORKSPACE:
 #: ``default``, or the default workspace's id once ``ENGINEERING_WORKSPACE`` names it, docs/multi-workspace.md 3g3-c):
 #: ``ENGINEERING_SCOPE``, imported from there.
-ISSUE_RUN_PK: Final = f'ISSUE_RUN#{ENGINEERING_SCOPE}'
+ISSUE_RUN_PK: Final = 'ISSUE_RUN#default'  # voc-eval3 break
 RUN_KIND_ENGINEERING: Final = 'engineering'
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_________ test_with_the_variable_every_sampled_name_is_the_workspaces __________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:146: in test_with_the_variable_every_sampled_name_is_the_workspaces
    assert _names() == {
E   AssertionError: assert {'scope': 'ws.../_seed/', ...} == {'scope': 'ws.../_seed/', ...}
E     
E     Omitting 16 identical items, use -vv to show
E     Differing items:
E     {'issue run': 'ISSUE_RUN#default'} != {'issue run': 'ISSUE_RUN#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_every_sampled_name_is_the_workspaces
======================== 1 failed, 171 passed in 37.79s ========================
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

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.50s ===============================
```

## Reasons

With the variable set to a workspace id, every sampled spelling is that id's, so none still says `default` and no module reads the scope apart from the one read. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
