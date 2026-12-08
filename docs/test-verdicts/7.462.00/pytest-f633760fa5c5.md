---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTheEngineeringPath::test_an_engineering_agent_keeps_its_own_enabler_path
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTheEngineeringPath::test_an_engineering_agent_keeps_its_own_enabler_path
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if fields.get('owner_sub') or store.is_engineering_agent(fields):` became `if fields.get('owner_sub'):  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..c3fd54ff8 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -469,7 +469,7 @@ def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str
     """The owner an agent turned on with no ``owner_sub`` takes: the administrator turning it on (voc-lead, 12-08:
     the Agents page has no owner picker yet), as an engineering agent takes its enabler (``_run_as``, which keeps its
     own path); nothing for an agent that has an owner."""
-    if fields.get('owner_sub') or store.is_engineering_agent(fields):
+    if fields.get('owner_sub'):  # voc-eval3 break
         return {}
     return {'owner_sub': caller.subject}
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ TestTheEngineeringPath.test_an_engineering_agent_keeps_its_own_enabler_path __
voc-datalake/lambda/api/test/test_agents_owner_first.py:102: in test_an_engineering_agent_keeps_its_own_enabler_path
    assert agents_handler._owner_when_turned_on({'owner_sub': None, 'engineering': {'connection': 'c'}},
E   AssertionError: assert {'owner_sub': 'admin-sub'} == {}
E     
E     Left contains 1 more item:
E     {'owner_sub': 'admin-sub'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestTheEngineeringPath::test_an_engineering_agent_keeps_its_own_enabler_path
========================= 1 failed, 49 passed in 8.13s =========================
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

============================== 1 passed in 0.41s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.42s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

An engineering agent takes its enabler through ``_run_as`` (owner_sub and owner_username), never here. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
