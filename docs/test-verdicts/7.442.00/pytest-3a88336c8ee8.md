---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_naming_another_project_stops_the_route_by_name
digest: 38b552a1a3e21d4cadba099cf0f0685ca35333f5f36703c42e1fc94013cf8c9e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_naming_another_project_stops_the_route_by_name
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A session naming another project than its pointer's is passed over. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -385,1 +385,1 @@
-        raise RouteStopped(SESSION_PROJECT_DIFFERS)
+        return
```

## Red

```
________ test_a_session_naming_another_project_stops_the_route_by_name _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py:123: in test_a_session_naming_another_project_stops_the_route_by_name
    assert (report.get('status'), report.get('reason')) == ('stopped', 'session_project_differs'), report
E   AssertionError: {'route': 'voice-sessions', 'status': 'ready', 'outcome': 'routed', 'read': 4, ...}
E   assert ('ready', None) == ('stopped', '...ject_differs')
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_naming_another_project_stops_the_route_by_name
============================== 1 failed in 0.87s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_naming_another_project_stops_the_route_by_name
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **tests_item**: a session naming another project stops the route (`session_project_differs`) and is never stamped.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
