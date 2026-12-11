---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_another_workspaces_session_and_one_no_pointer_names_are_left
digest: b10f772d2fd0aaa226896f4d2252e8414a606fe95be739b4a7fe7c4bb97528b5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 688a5a0a4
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

3h-M3-4, the routes, R1: the deployment's API tokens and MCP grants are routed to default after M3's mark.
- `migration_routes.route_tokens`: each `MCPGTOKEN` / `TOKEN#{id}` row whose `workspace` is absent or null gets
  default's id by a conditional write (the row exists, its `workspace` still absent or null); one of another workspace,
  or holding a value that names none, is left as it is (`elsewhere`). Only the routing fields are read, never a
  secret's hash. A dry run writes nothing; a rerun routes nothing twice.
- The serving record: one page (a fixed count of rows) a record in `WS#{d}` / `MIGRATION#serving#tokens#{page}`, the
  migration key's HMAC of each serving row's routing fields only, and a closing `#end` record (its pages, `done`).
- It stops by name: the run's guard before each page (no write before it), a row changed between its read and its
  write, more pages than the cap; what a stopped page routed is recorded, the closing record left not done.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_another_workspaces_session_and_one_no_pointer_names_are_left
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Another workspace's session is taken for the deployment's and overwritten (three walls, broken together: the session's check, the row's classification and the write's condition). (Refitted at train 47's (A), 688a5a0a4: The session and classification hunks apply as recorded; set_if_absent's condition, re-indented, gets the same always-true `OR attribute_exists(#attribute)` in its own `condition = ...` statement.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -369,1 +369,1 @@
-    elif current is not None:
+    elif False:
@@ -429,1 +429,1 @@
-    if current is not None and current != ws:
+    if False:
@@ -726,5 +726,6 @@
-        held = ''.join(f' AND #e{index} = :e{index}' for index in range(len(expect)))
-        return _written(lambda: resource.Table(tables[table]).update_item(
-            Key=key, UpdateExpression='SET #attribute = :value',
-            ConditionExpression=('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
-                                 f'OR attribute_type(#attribute, :null)){held}'),
+        held = ''.join(f' AND #e{index} = :e{index}' for index in range(len(expect)))
+        condition = ('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
+                     f'OR attribute_type(#attribute, :null) OR attribute_exists(#attribute)){held}')
+        return _written(lambda: resource.Table(tables[table]).update_item(
+            Key=key, UpdateExpression='SET #attribute = :value',
+            ConditionExpression=condition,
```

## Red

```
______ test_another_workspaces_session_and_one_no_pointer_names_are_left _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py:85: in test_another_workspaces_session_and_one_no_pointer_names_are_left
    assert rows['VOICE#s2', 'SESSION'].get('workspace_id') == OTHER_WS
E   AssertionError: assert 'ws_01JC3Q8ZK...9X2Y4A5B6C7D8' == 'ws_01JC3Q8ZK...9X2Y4A5B6C7D9'
E     
E     - ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9
E     ?                             ^
E     + ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8
E     ?                             ^
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_another_workspaces_session_and_one_no_pointer_names_are_left
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_another_workspaces_session_and_one_no_pointer_names_are_left
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: another workspace's session keeps its id, a session no pointer names gets none, and a gone row is not made.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
