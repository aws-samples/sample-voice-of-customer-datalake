---
item: 7.395.00
test: voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
```

## Break

(Refitted to the code as it is now, the same rule: The agent's session is never handed the scope: with the variable set, the session's ENGINEERING_WORKSPACE is put but empty instead of the run's workspace id, so the test's own comparison with WORKSPACE_ID fails.) the agent's session is never handed the scope (`AgentSpec.environment`'s branch never taken). In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/interface.py b/voc-datalake/lambda/engineering/runtime/interface.py
index b2ea06f2d..533bd96ba 100644
--- a/voc-datalake/lambda/engineering/runtime/interface.py
+++ b/voc-datalake/lambda/engineering/runtime/interface.py
@@ -133,7 +133,7 @@ class AgentSpec:
         if WORKSPACE != DEFAULT_ENGINEERING_SCOPE:
             # The scope the runtime keys this run under (docs/multi-workspace.md 3g3-c): the harness's own
             # connectors/identity.py reads it, so the agent's keys are the run's. Unset for ``default``, as before.
-            env[WORKSPACE_ENV] = WORKSPACE
+            env[WORKSPACE_ENV] = ''  # voc-eval3 break
         return env
 
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_with_the_variable_an_agents_session_is_handed_the_scope _________
voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py:187: in test_with_the_variable_an_agents_session_is_handed_the_scope
    assert _session_env()[engineering_scope.ENGINEERING_WORKSPACE_ENV] == WORKSPACE_ID
E   AssertionError: assert '' == 'ws_01JD8X6V3...5R7T9W2M4N6PA'
E     
E     - ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA
=========================== short test summary info ============================
FAILED voc-datalake/lambda/engineering/connectors/test/test_engineering_workspace_scope.py::test_with_the_variable_an_agents_session_is_handed_the_scope
============================== 1 failed in 0.54s ===============================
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

============================== 1 passed in 0.50s ===============================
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

============================== 1 passed in 0.48s ===============================
```

## Reasons

Set, the runtime hands every agent's session the scope, so the harness's own identity reads the run's. Red on this break at its own assertion. Real path: the modules as they import the one read (shared/engineering_scope.py), reloaded with the variable set or unset; nothing of the rule under test mocked. Not a tautology: the expected names are the test's literals (`default`'s, and a made-up workspace id's), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind a setting no deployment sets yet (`ENGINEERING_WORKSPACE`, `-c engineeringWorkspace`): pre-judged on c23d2ef3c with 12 breaks (voc-eval3's 16:35 line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 23's frozen sha (05fd5383d): the entry moved with 7.424.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
