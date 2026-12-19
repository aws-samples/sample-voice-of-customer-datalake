---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_a_create_whose_registry_put_fails_writes_no_agent
digest: 3d740759e61cd403ebe8d7f6da1a0e8c4c02fdddd4e3b31e13b62142a153a469
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_a_create_whose_registry_put_fails_writes_no_agent
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2, W1a, W1b v2 and the W1 fixes applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The registry row is put after the agent's write, so a failed put leaves an agent written that no tick wakes. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -808,19 +808,19 @@
-    _mark_on(table, fields, workspace, stamp)
-    item = {
-        **agent_key(agent_id, workspace=workspace),
-        'gsi1pk': listing_pk(AGENTS_GSI_PK, workspace=workspace),
-        'gsi1sk': fields['name'], 'agent_id': agent_id, **fields, 'owner_sub': fields.get('owner_sub') or created_by,
-        'status': AGENT_STATUS_ACTIVE, 'created_by': created_by, 'created_at': stamp,
-        'updated_by': created_by, 'updated_at': stamp,
-        # New reviews are counted from creation, never from the start of history.
-        'last_run_cursor': stamp, 'runs_total': 0,
-    }
-    try:
-        if workspace is None:
-            table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
-        else:
-            _transact(table, [{'Put': {'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}},
-                              _registry_entry(f'AGENT#{agent_id}', 'agent_id', agent_id, stamp, workspace)], workspace)
-    except (ClientError, BotoCoreError) as exc:
-        raise _service_error('create the agent', exc) from exc
-    return item
+    item = {
+        **agent_key(agent_id, workspace=workspace),
+        'gsi1pk': listing_pk(AGENTS_GSI_PK, workspace=workspace),
+        'gsi1sk': fields['name'], 'agent_id': agent_id, **fields, 'owner_sub': fields.get('owner_sub') or created_by,
+        'status': AGENT_STATUS_ACTIVE, 'created_by': created_by, 'created_at': stamp,
+        'updated_by': created_by, 'updated_at': stamp,
+        # New reviews are counted from creation, never from the start of history.
+        'last_run_cursor': stamp, 'runs_total': 0,
+    }
+    try:
+        if workspace is None:
+            table.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
+        else:
+            _transact(table, [{'Put': {'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}},
+                              _registry_entry(f'AGENT#{agent_id}', 'agent_id', agent_id, stamp, workspace)], workspace)
+    except (ClientError, BotoCoreError) as exc:
+        raise _service_error('create the agent', exc) from exc
+    _mark_on(table, fields, workspace, stamp)
+    return item
```

## Red

```
_ TestTheRegistryOfWorkspacesWithAnAgentOn.test_a_create_whose_registry_put_fails_writes_no_agent _
<scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py:408: in test_a_create_whose_registry_put_fails_writes_no_agent
    assert _rows(env.agents) == []
E   AssertionError: assert [{'pk': 'WS#w...00:00+00:00'}] == []
E     
E     Left contains 2 more items, first extra item: {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_df75214ebc1e', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', ...}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_a_create_whose_registry_put_fails_writes_no_agent
============================== 1 failed in 2.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_a_create_whose_registry_put_fails_writes_no_agent
============================== 1 passed in 2.08s ===============================
```

```
============================== 1 passed in 2.26s ===============================
```

```
============================== 1 passed in 1.66s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the registry row is put after the agent's write, so a failed put leaves an agent written that no tick wakes).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
