---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
digest: 33ddb0b70ec6b876606eaf029c9a414d3ea7f8c7429e87563ce88e3a6fee499e
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 05fd5383dc2731e73d97153ea186ddf34350d0f6
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
```

## Break

the agent's session is never handed the scope (`AgentSpec.environment`'s branch never taken). In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/interface.py b/voc-datalake/lambda/engineering/runtime/interface.py
index b2ea06f2d..c3f559c0f 100644
--- a/voc-datalake/lambda/engineering/runtime/interface.py
+++ b/voc-datalake/lambda/engineering/runtime/interface.py
@@ -130,7 +130,7 @@ class AgentSpec:
             env['VOC_BOARD_URL'] = self.board_url
         if self.broker_url:
             env['VOC_BROKER_URL'] = self.broker_url
-        if WORKSPACE != DEFAULT_ENGINEERING_SCOPE:
+        if False:  # voc-eval3 break
             # The scope the runtime keys this run under (docs/multi-workspace.md 3g3-c): the harness's own
             # connectors/identity.py reads it, so the agent's keys are the run's. Unset for ``default``, as before.
             env[WORKSPACE_ENV] = WORKSPACE
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_with_the_variable_an_agents_session_is_handed_the_scope _________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:187: in test_with_the_variable_an_agents_session_is_handed_the_scope
    assert _session_env()[engineering_scope.ENGINEERING_WORKSPACE_ENV] == WORKSPACE_ID
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   KeyError: 'ENGINEERING_WORKSPACE'
=========================== short test summary info ============================
FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
============================== 1 failed in 0.50s ===============================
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

============================== 1 passed in 0.47s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py . [100%]

============================== 1 passed in 0.46s ===============================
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

## Reasons

Set, the runtime hands every agent's session the scope, so the harness's own identity reads the run's. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 23's frozen sha (05fd5383d): the entry moved with 7.424.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
