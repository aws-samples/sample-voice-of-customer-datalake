---
item: 7.443.00
test: voc-datalake/lambda/shared/test/test_migration_routes_deleted.py::test_two_projects_a_page_record_each_page_and_close_by_their_count
digest: f0bd95c1bd7b36288203a0c94010ff2cb525f07546439e948c6a4cbe17a065b9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_deleted.py::test_two_projects_a_page_record_each_page_and_close_by_their_count
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The closing record always names one page. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -321,1 +321,1 @@
-                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
+                store.put_record(closing_record(ws, route.name, pages=1, done=True))
```

## Red

```
______ test_two_projects_a_page_record_each_page_and_close_by_their_count ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_deleted.py:114: in test_two_projects_a_page_record_each_page_and_close_by_their_count
    assert int(serving_records(workspaces, ROUTE)[f'MIGRATION#serving#{ROUTE}#end'].get('pages', -1)) == 3
E   AssertionError: assert 1 == 3
E    +  where 1 = int(Decimal('1'))
E    +    where Decimal('1') = <built-in method get of dict object at 0xfa3b0cf6e380>('pages', -1)
E    +      where <built-in method get of dict object at 0xfa3b0cf6e380> = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#serving#deleted-projects#end', 'route': 'deleted-projects', 'pages': Decimal('1'), ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_deleted.py::test_two_projects_a_page_record_each_page_and_close_by_their_count
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_deleted.py::test_two_projects_a_page_record_each_page_and_close_by_their_count
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: with two projects a page, the route marks 3, finds 1 already, and closes by a count of 3 pages.
- **real_path**: the route's own `route_deleted_projects` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry and the deployment's project `META` rows; its clock the test's.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
