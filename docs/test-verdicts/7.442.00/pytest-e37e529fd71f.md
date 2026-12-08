---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_one_project_a_page_records_each_page_and_closes_by_their_count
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_one_project_a_page_records_each_page_and_closes_by_their_count
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The closing record always names one page. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -273,1 +273,1 @@
-                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
+                store.put_record(closing_record(ws, route.name, pages=1, done=True))
```

## Red

```
_____ test_one_project_a_page_records_each_page_and_closes_by_their_count ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py:113: in test_one_project_a_page_records_each_page_and_closes_by_their_count
    assert int(records[f'MIGRATION#serving#{ROUTE}#end'].get('pages', -1)) == 2
E   AssertionError: assert 1 == 2
E    +  where 1 = int(Decimal('1'))
E    +    where Decimal('1') = <built-in method get of dict object at 0xfbe610a3d100>('pages', -1)
E    +      where <built-in method get of dict object at 0xfbe610a3d100> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#serving#voice-sessions#end', 'route': 'voice-sessions', 'pages': Decimal('1'), ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_one_project_a_page_records_each_page_and_closes_by_their_count
============================== 1 failed in 0.84s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_one_project_a_page_records_each_page_and_closes_by_their_count
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

## Reasons

- **tests_item**: with one project a page, two page records of one session each, closed by a count of 2.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
