---
item: 7.580.00
test: voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3
digest: e9d89225fea72f7bbd7995978c250b0e10c83cc0d057aad3d3df8e84c5e40e38
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

The Agents API's create path no longer refuses an engineering flow in a workspace's library.

```diff
diff --git a/voc-datalake/lambda/api/agents_handler.py b/voc-datalake/lambda/api/agents_handler.py
--- a/voc-datalake/lambda/api/agents_handler.py
+++ b/voc-datalake/lambda/api/agents_handler.py
@@ -1154,7 +1154,7 @@
     definition = _valid_definition(raw)
     if isinstance(definition, Response):
         return definition
-    _refuse_engineering_flow_in_workspace(definition, context)
+    pass  # voc-eval break
     if definition['schema'] == workflow_schema.SCHEMA_V2 and not engineering_agents_on():
         # Every way to a new workflow comes here (POST /workflows: New, the editor's Save as, an imported draft saved
         # as new, the assistant's create card; and the assistant's …/duplicate): a NEW engineering flow only where the
```

## Red

```
____ test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3 _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py:85: in test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3
    assert '_refuse_engineering_flow_in_workspace(definition, context)' in agents
E   assert '_refuse_engineering_flow_in_workspace(definition, context)' in '"""Agents API Lambda - Handles /agents/* and /workflows/*.\n\nAutonomous agents (crews that go from reviews to a prot..._handler(event: dict, context: Any) -> dict:\n    """Main Lambda handler."""\n    return app.resolve(event, context)\n'
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_engineering_tie.py::test_engineering_flows_stay_out_of_a_workspaces_library_until_slice_3
============================== 1 passed in 0.62s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **Tests the item.** Engineering flows stay out of a workspaces library until slice 3.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the Agents API's create path no longer refuses an engineering flow in a workspace's library), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.580.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
