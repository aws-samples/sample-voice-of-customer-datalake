---
item: 7.470.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
digest: 50694287809499871bb327ae0de095b2f20c5dce8c1a002b3e9722591f528b28
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
```

## Break

In `voc-datalake/lambda/shared/agents_store.py`, `if workspace is not None:` became `if False:  # voc-eval3 break`. In my scratch tree at train 29's frozen sha (e1b8b3850, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/agents_store.py b/voc-datalake/lambda/shared/agents_store.py
index 4acdb63e1..b3cd5a215 100644
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -1373,7 +1373,7 @@
     ]
     if request.issue_claim is not None:
         items.append({'Put': {'Item': dict(request.issue_claim), 'ConditionExpression': 'attribute_not_exists(pk)'}})
-    if workspace is not None:
+    if False:  # voc-eval3 break
         # The run's journal in the workspace's registry (``RUN#{run}``), which its hard delete walks
         # (jobs/workspace_delete/sweeps.py ``_AGENT_REGISTRY_KINDS``); last, so the issue claim keeps its place.
         items.append(_registry_entry(f'RUN#{run_id}', 'run_id', run_id, stamp, workspace))
```

## Red

```
voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py:52: in test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
E   AssertionError: assert None == 'ar_01a250600600d81d29c9'
E    +  where None = <built-in method get of dict object at 0xe535230d9dc0>('run_id')
E    +    where <built-in method get of dict object at 0xe535230d9dc0> = {}.get
E    +      where {} = <built-in method get of dict object at 0xe53522e0ef00>(('WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT_REGISTRY', 'RUN#ar_01a250600600d81d29c9'), {})
E    +        where <built-in method get of dict object at 0xe53522e0ef00> = {('WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT#ag_4321d0f0fa31', 'META'): {'pk': 'WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AGENT#ag...NT_REGISTRY', 'sk': 'AGENT#ag_4321d0f0fa31', 'agent_id': 'ag_4321d0f0fa31', 'created_at': '2026-12-07T12:00:00+00:00'}}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
============================== 1 failed in 0.60s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace_runs.py::TestARunInAWorkspace::test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

`test_its_start_writes_the_workspaces_keys_its_listing_and_its_registry_row`: as its name says. Real path: the agents' run store, the Agents API through its handler, the conductor's and the runtime's scope gates, over moto's tables (Step Functions a stand-in); nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 15:2x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged on its rewrite** by voc-eval2/1 at train 48's 6e6183324 (7.561.00): the test was REJECTed (pytest-a87fc574698b.reject-1.md) because no break of its rule was red at its own assertion; 7.561.00 rewrote it to the shape fix that record named. The Break above is that record's, and the Red and Green are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 48 (at 6e6183324) as 7.470.00, taken for voc-eval (voc-lead's 11:09: train 48's records): a later carry edited this test's file or its chain, which moved its digest.
