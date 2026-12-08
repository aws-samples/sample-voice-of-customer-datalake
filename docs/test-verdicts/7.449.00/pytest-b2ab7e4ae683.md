---
item: 7.449.00
test: voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_routed_between_the_read_and_the_write_is_never_overwritten
digest: 57bfc68789a3a9da392c2704e604cc62f54fe547d621067e681aeeddbb3dd04c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: a38210c7d
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_routed_between_the_read_and_the_write_is_never_overwritten
```

Every run below is this command, run from the root of a scratch tree checked out at a38210c7d (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The overwrite's condition lets a route be overwritten. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -672,1 +672,1 @@
-            Item=dict(item), ConditionExpression='attribute_exists(#pk) AND attribute_not_exists(#absent)',
+            Item=dict(item), ConditionExpression='attribute_exists(#pk) AND (attribute_not_exists(#absent) OR attribute_exists(#absent))',
```

## Red

```
____ test_a_link_routed_between_the_read_and_the_write_is_never_overwritten ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_links.py:163: in test_a_link_routed_between_the_read_and_the_write_is_never_overwritten
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_changed'), report
E   AssertionError: {'route': 'review-links', 'status': 'ready', 'outcome': 'routed', 'read': 4, ...}
E   assert ('ready', None) == ('stopped', 'link_changed')
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_routed_between_the_read_and_the_write_is_never_overwritten
============================== 1 failed in 0.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_routed_between_the_read_and_the_write_is_never_overwritten
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

## Reasons

- **tests_item**: a link routed elsewhere between the read and the overwrite keeps that route and the route stops (`link_changed`).
- **real_path**: the route's own `route_review_links` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects (the deployment's links, default's copies and registry) and voc-workspaces (the saved links and the record).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
