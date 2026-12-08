---
item: 7.467.01
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger
digest: 0df6a81c9cb9247e1ba96e238c23b596af137e5a4354f6a069cddf41c83dbfc7
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The heartbeat skips an agent that is on with no owner, named, instead of reading its trigger again every tick; the owner refusals carry codes and say which race they lost (7.462.00's follow-up).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger
```

## Break

In `voc-datalake/lambda/agents/heartbeat/handler.py`, `if not _has_owner(agent):` became `if False:  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/agents/heartbeat/handler.py b/voc-datalake/lambda/agents/heartbeat/handler.py
index 61312178e..69ee0fa6b 100644
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -453,7 +453,7 @@ def process_agent(table: Any, agent: Mapping[str, Any], ctx: Context) -> str:
     """One agent's tick; the outcome (``started`` or a skip reason)."""
     if _heal_lock(table, agent, ctx.now):
         return 'active_run'
-    if not _has_owner(agent):
+    if False:  # voc-eval3 break
         # (7.467.01, VBF-2 part b2's follow-up) no run starts without an owner (agents_store.start_run), so its trigger would stay
         # due and be read again every tick: skipped, named, before any trigger is read.
         return store.record_skip(table, agent, NO_OWNER)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestAnAgentOnWithNoOwner.test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger _
voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py:58: in test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger
    result = hb.run_heartbeat(eng._context(), now=eng.NOW)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/agents/heartbeat/handler.py:549: in run_heartbeat
    outcome = process_agent(table, agent, ctx)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/agents/heartbeat/handler.py:464: in process_agent
    return _engineering_tick(table, agent, ctx)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/lambda/agents/heartbeat/handler.py:421: in _engineering_tick
    prepared = engineering.ready(table, agent)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1176: in __call__
    return self._mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1180: in _mock_call
    return self._execute_mock_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/unittest/mock.py:1241: in _execute_mock_call
    raise effect
E   AssertionError: its readiness was read

FAILED voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py::TestAnAgentOnWithNoOwner::test_an_engineering_agent_is_skipped_before_its_readiness_and_trigger
============================== 4 failed in 0.88s ===============================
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

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.43s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_no_owner.py .   [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

The same skip, before engineering.ready (its connection) and evaluate (its issues or reviews). Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
