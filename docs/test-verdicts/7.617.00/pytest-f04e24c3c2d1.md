---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off
digest: 484108a7d9d94d30579fdd2266720105c7967bfbe131b9407f0a63e7dc9e3e09
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2, W1a, W1b v2 and the W1 fixes applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

The registry row is put after the agent's update, so a failed put leaves the agent on with no row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_store.py
+++ b/voc-datalake/lambda/shared/agents_store.py
@@ -844,30 +844,31 @@
-    _mark_on(table, fields, workspace, iso(now))
-    to_set = {**fields, 'updated_by': updated_by, 'updated_at': iso(now)}
-    if 'name' in fields:
-        to_set['gsi1sk'] = fields['name']
-    clause, names, values = set_clause(to_set)
-    condition = 'attribute_exists(pk)'
-    if not allow_archived:
-        condition += ' AND #status <> :archived'
-        names['#status'] = 'status'
-        values[':archived'] = AGENT_STATUS_ARCHIVED
-    if owner_read is not ANY_OWNER:
-        names['#owner_read'] = 'owner_sub'
-        if isinstance(owner_read, str) and owner_read:
-            condition += ' AND #owner_read = :owner_read'
-            values[':owner_read'] = owner_read
-        else:
-            condition += (' AND (attribute_not_exists(#owner_read) OR attribute_type(#owner_read, :owner_null)'
-                          ' OR #owner_read = :owner_empty)')
-            values.update({':owner_null': 'NULL', ':owner_empty': ''})
-    try:
-        return _calls(table, workspace).update_item(
-            Key=agent_key(agent_id, workspace=workspace), UpdateExpression=f'SET {clause}',
-            ConditionExpression=condition, ExpressionAttributeNames=names, ExpressionAttributeValues=values,
-            ReturnValues='ALL_NEW',
-        )['Attributes']
-    except ClientError as exc:
-        if is_conditional_check_failure(exc):
-            if owner_read is not ANY_OWNER and _still_there(table, agent_id, workspace, allow_archived):
-                raise ConflictError(OWNER_MOVED, code=OWNER_MOVED_CODE) from exc
-            raise NotFoundError('Agent not found') from exc
+    to_set = {**fields, 'updated_by': updated_by, 'updated_at': iso(now)}
+    if 'name' in fields:
+        to_set['gsi1sk'] = fields['name']
+    clause, names, values = set_clause(to_set)
+    condition = 'attribute_exists(pk)'
+    if not allow_archived:
+        condition += ' AND #status <> :archived'
+        names['#status'] = 'status'
+        values[':archived'] = AGENT_STATUS_ARCHIVED
+    if owner_read is not ANY_OWNER:
+        names['#owner_read'] = 'owner_sub'
+        if isinstance(owner_read, str) and owner_read:
+            condition += ' AND #owner_read = :owner_read'
+            values[':owner_read'] = owner_read
+        else:
+            condition += (' AND (attribute_not_exists(#owner_read) OR attribute_type(#owner_read, :owner_null)'
+                          ' OR #owner_read = :owner_empty)')
+            values.update({':owner_null': 'NULL', ':owner_empty': ''})
+    try:
+        done = _calls(table, workspace).update_item(
+            Key=agent_key(agent_id, workspace=workspace), UpdateExpression=f'SET {clause}',
+            ConditionExpression=condition, ExpressionAttributeNames=names, ExpressionAttributeValues=values,
+            ReturnValues='ALL_NEW',
+        )['Attributes']
+        _mark_on(table, fields, workspace, iso(now))
+        return done
+    except ClientError as exc:
+        if is_conditional_check_failure(exc):
+            if owner_read is not ANY_OWNER and _still_there(table, agent_id, workspace, allow_archived):
+                raise ConflictError(OWNER_MOVED, code=OWNER_MOVED_CODE) from exc
+            raise NotFoundError('Agent not found') from exc
```

## Red

```
_ TestTheRegistryOfWorkspacesWithAnAgentOn.test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off _
<scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py:417: in test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off
    assert _found(store.get_agent(env.agents, agent['agent_id'], workspace=A)).get('enabled') is not True
E   AssertionError: assert True is not True
E    +  where True = <built-in method get of dict object at 0xf87a45b93380>('enabled')
E    +    where <built-in method get of dict object at 0xf87a45b93380> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_4bee7d8ae0d5', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', ...}.get
E    +      where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_4bee7d8ae0d5', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', ...} = _found({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_4bee7d8ae0d5', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', ...})
E    +        where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENT#ag_4bee7d8ae0d5', 'sk': 'META', 'gsi1pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#AGENTS', 'gsi1sk': 'Shipping crew', ...} = <function get_agent at 0xf87a48eb6350>(dynamodb.Table(name='test-agents'), 'ag_4bee7d8ae0d5', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +          where <function get_agent at 0xf87a48eb6350> = store.get_agent
E    +          and   dynamodb.Table(name='test-agents') = AgentsEnv(resource=dynamodb.ServiceResource(), agents=dynamodb.Table(name='test-agents'), aggregates=dynamodb.Table(na...test-feedback-agents'), sfn=<MagicMock id='273204038504464'>, workspaces=dynamodb.Table(name='test-workspaces-agents')).agents
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off
============================== 1 failed in 1.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_store_workspace.py::TestTheRegistryOfWorkspacesWithAnAgentOn::test_an_update_turning_an_agent_on_whose_registry_put_fails_leaves_it_off
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.68s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (the registry row is put after the agent's update, so a failed put leaves the agent on with no row).
- **real_path**: it drives the product's own code (agents_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion or expectation fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
