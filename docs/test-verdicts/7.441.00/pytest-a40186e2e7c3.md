---
item: 7.441.00
test: voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there
digest: f57b37540e8605f1b832dd18ae72391bd1b2f409392fd24c5b986cfde500768e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The write's condition takes a stored null `workspace` for a value. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -540,2 +540,2 @@
-                ConditionExpression=('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
-                                     f'OR attribute_type(#attribute, :null)){held}'),
+                ConditionExpression=('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
+                                     f'OR (attribute_type(#attribute, :null) AND attribute_not_exists(#pk))){held}'),
```

## Red

```
_____ test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there _____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py:55: in test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there
    assert (report.get('status'), report.get('outcome'), report.get('routed'), report.get('already')) \
E   AssertionError: assert ('stopped', None, 3, 0) == ('ready', 'routed', 3, 1)
E     
E     At index 0 diff: 'stopped' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_each_deployment_token_and_grant_gets_defaults_id_and_acts_there
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: each deployment token and grant, the one stored null too, acts in default after the route; nothing else of a row changes.
- **real_path**: the route's own `route_tokens` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding the test's tokens and grants.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
