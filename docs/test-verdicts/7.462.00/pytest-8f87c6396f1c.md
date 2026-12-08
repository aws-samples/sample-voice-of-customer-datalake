---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]
digest: 0c2085c3366f2e50e20ad546f59177aef4a7c0f4455e61633446a42f97e211cd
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

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]'
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `return {'owner_sub': caller.subject}` became `return {}  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..86dc79c6a 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -471,7 +471,7 @@ def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str
     own path); nothing for an agent that has an owner."""
     if fields.get('owner_sub') or store.is_engineering_agent(fields):
         return {}
-    return {'owner_sub': caller.subject}
+    return {}  # voc-eval3 break
 
 
 def _refuse_ownerless_run(agent: Mapping[str, Any]) -> None:
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTurningOnAnOwnerlessAgent.test_turning_it_on_makes_the_administrator_its_owner[enable] _
voc-datalake/lambda/api/test/test_agents_owner_first.py:49: in test_turning_it_on_makes_the_administrator_its_owner
    assert (status, body['agent']['enabled'], body['agent']['owner_sub']) == (200, True, ADMIN)
E   AssertionError: assert (200, True, None) == (200, True, 'admin-sub')
E     
E     At index 2 diff: None != 'admin-sub'
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTurningOnAnOwnerlessAgent::test_turning_it_on_makes_the_administrator_its_owner[enable]
========================= 4 failed, 13 passed in 2.30s =========================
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

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.63s ===============================
```

## Reasons

`test_turning_it_on_makes_the_administrator_its_owner`: as its name says. This case: `enable`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (4 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
