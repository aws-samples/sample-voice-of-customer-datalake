---
item: 7.462.00
test: voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
```

## Break

In `voc-datalake/lambda/api/agents_handler.py`, `if not agent.get('owner_sub'):; ' AND attribute_type(#owner, :text) AND #owner <> :nobody')` became `if False:  # voc-eval3 break; ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
index 5bde67894..6d3158a86 100644
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -476,7 +476,7 @@ def _owner_when_turned_on(fields: Mapping[str, Any], caller: Caller) -> dict[str
 
 def _refuse_ownerless_run(agent: Mapping[str, Any]) -> None:
     """409 for a run of an agent with no ``owner_sub`` (Run now, a decided run's resume): it would act as no one."""
-    if not agent.get('owner_sub'):
+    if False:  # voc-eval3 break
         raise ConflictError(OWNER_FIRST, code=OWNER_FIRST_CODE)
 
 
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index ead471826..a2ccd28ed 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1323,7 +1323,7 @@ def start_run(table: Any, agent: Mapping[str, Any], request: RunStart, *, now: d
     values.update({':archived': AGENT_STATUS_ARCHIVED, ':zero': 0, ':inc': 1, ':text': 'S', ':nobody': ''})
     update = f'SET {clause}, runs_total = if_not_exists(runs_total, :zero) + :inc'
     condition = ('attribute_exists(pk) AND #status <> :archived AND attribute_not_exists(active_run_id)'
-                 ' AND attribute_type(#owner, :text) AND #owner <> :nobody')
+                 ' AND (attribute_type(#owner, :text) OR attribute_not_exists(#owner) OR #owner = :nobody)')  # voc-eval3 break
     if request.counts_against_daily_cap:
         cap_set, cap_condition, cap_values = _daily_cap_clause(agent, now.strftime('%Y-%m-%d'), request.daily_cap)
         update, condition = f'{update}, {cap_set}', f'{condition} AND {cap_condition}'
```

## Red

The test file run on this break; its section, red at its own assertion:

```
______ TestNoRunActsAsNoOne.test_run_now_of_an_ownerless_agent_is_refused ______
voc-datalake/lambda/api/test/test_agents_owner_first.py:116: in test_run_now_of_an_ownerless_agent_is_refused
    assert (status, body['error']) == (409, agents_handler.OWNER_FIRST)
                    ^^^^^^^^^^^^^
E   KeyError: 'error'

FAILED voc-datalake/lambda/api/test/test_agents_owner_first.py::TestNoRunActsAsNoOne::test_run_now_of_an_ownerless_agent_is_refused
========================= 2 failed, 15 passed in 2.19s =========================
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

============================== 1 passed in 0.61s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_agents_owner_first.py .                [100%]

============================== 1 passed in 0.62s ===============================
```

## Reasons

`test_run_now_of_an_ownerless_agent_is_refused`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
