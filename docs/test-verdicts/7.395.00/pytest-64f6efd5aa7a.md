---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_every_sampled_name_is_the_workspaces
digest: fa83f463fdd61a885bc19b26c3f3755d694aba85cf3cf80ce066aa35071e7f15
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_with_the_variable_every_sampled_name_is_the_workspaces __________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:148: in test_with_the_variable_every_sampled_name_is_the_workspaces
    assert _names() == {
E   AssertionError: assert {'scope': 'ws.../_seed/', ...} == {'scope': 'ws.../_seed/', ...}
E     
E     Omitting 16 identical items, use -vv to show
E     Differing items:
E     {'issue run': 'ISSUE_RUN#default'} != {'issue run': 'ISSUE_RUN#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'}
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_every_sampled_name_is_the_workspaces
============================== 1 failed in 0.53s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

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

============================== 1 passed in 0.47s ===============================
```

## Reasons

With the variable set to a workspace id, every sampled spelling is that id's, so none still says `default` and no module reads the scope apart from the one read. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 23's frozen sha (05fd5383d): the entry moved with 7.424.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
