---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestTheEndsListingRemoval::test_a_key_outside_the_workspace_is_refused_before_anything_is_sent
digest: 50694287809499871bb327ae0de095b2f20c5dce8c1a002b3e9722591f528b28
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-l/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-r2a: a run of default's agent in default's workspace, started, cancelled and decided by a person (the Mac's 22:08: 3g3-r in the one-scope shape).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestTheEndsListingRemoval::test_a_key_outside_the_workspace_is_refused_before_anything_is_sent
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `if not (workspace.owns(update['Key']['pk']) and len(parts) == 2 and parts[0].startswith('SET ')):` became `if not (len(parts) == 2 and parts[0].startswith('SET ')):  # voc-eval3 break: the key not checked`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 4acdb63e1..cb5aa1b9f 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1493,7 +1493,7 @@ def run_end_calls(table: Any, update: Mapping[str, Any], *, workspace: Workspace
     expression = str(update.get('UpdateExpression') or '')
     names = update.get('ExpressionAttributeNames') or {}
     parts = _REMOVE_CLAUSE.split(expression)
-    if not (workspace.owns(update['Key']['pk']) and len(parts) == 2 and parts[0].startswith('SET ')):
+    if not (len(parts) == 2 and parts[0].startswith('SET ')):  # voc-eval3 break: the key not checked
         raise OutOfScopeError("a run's end outside its own listing")
     removed = {names.get(name.strip(), name.strip()) for name in parts[1].split(',')}
     partitions = set(PARTITION_ATTRIBUTES) | _LISTING_ATTRIBUTES
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheEndsListingRemoval.test_a_key_outside_the_workspace_is_refused_before_anything_is_sent _
voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py:111: in test_a_key_outside_the_workspace_is_refused_before_anything_is_sent
    with pytest.raises(OutOfScopeError):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE OutOfScopeError
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestTheEndsListingRemoval::test_a_key_outside_the_workspace_is_refused_before_anything_is_sent
============================== 1 failed in 0.38s ===============================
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

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.35s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py .    [100%]

============================== 1 passed in 0.35s ===============================
```

## Reasons

`test_a_key_outside_the_workspace_is_refused_before_anything_is_sent`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
