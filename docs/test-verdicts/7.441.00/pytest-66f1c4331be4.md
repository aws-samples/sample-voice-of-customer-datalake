---
item: 7.441.00
test: voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_the_route_never_reads_a_tokens_secret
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_the_route_never_reads_a_tokens_secret
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The route's read also projects the secret's hash. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -523,2 +523,2 @@
-        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
-        by_prefix = bool(sk_prefix)  # DynamoDB refuses an empty prefix: none reads the whole partition
+        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields, 'secret_hash')))}
+        by_prefix = bool(sk_prefix)  # DynamoDB refuses an empty prefix: none reads the whole partition
```

## Red

```
__________________ test_the_route_never_reads_a_tokens_secret __________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py:117: in test_the_route_never_reads_a_tokens_secret
    assert all(set(row) <= set(routes.TOKEN_ROUTING_FIELDS) for row in rows)
E   assert False
E    +  where False = all(<generator object test_the_route_never_reads_a_tokens_secret.<locals>.<genexpr> at 0xecf2672b7790>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_the_route_never_reads_a_tokens_secret
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_the_route_never_reads_a_tokens_secret
============================== 1 passed in 0.76s ===============================
```

```
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **tests_item**: the route's reads hold the routing fields only.
- **real_path**: the route's own `route_tokens` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding the test's tokens and grants.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
