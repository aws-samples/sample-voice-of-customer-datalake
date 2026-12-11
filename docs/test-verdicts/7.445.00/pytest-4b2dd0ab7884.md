---
item: 7.445.00
test: voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches
digest: 288e4a82648a074ce89113ae03c7a14fde2f582fb75eef6d4849fcb1fe5b1293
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The record no longer digests `enabled_at`. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -155,1 +155,1 @@
-PLUGIN_ROUTING_FIELDS: Final = ('pk', 'sk', 'enabled_by', 'enabled_at')
+PLUGIN_ROUTING_FIELDS: Final = ('pk', 'sk', 'enabled_by')
```

## Red

```
_ test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches __
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py:119: in test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches
    assert routes.serving_digest(KEY, again, routes.PLUGIN_ROUTING_FIELDS) not in routes.unpacked_digests(record)
E   AssertionError: assert '30514e0bf5b7b0c9acd285dad59632e5411be4728a13ee40d6c0418c8a4d1cb4' not in ['30514e0bf5b7b0c9acd285dad59632e5411be4728a13ee40d6c0418c8a4d1cb4', '4ec9462bcf813b0e2a6ec373c223f06afdf9d1c176994b4ffa4df1cd40c79ec3']
E    +  where '30514e0bf5b7b0c9acd285dad59632e5411be4728a13ee40d6c0418c8a4d1cb4' = <function serving_digest at 0xf8a017bc17a0>(b'kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk', {'pk': 'PLUGIN#webhook_survey', 'sk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'enabled_by': 'migration', 'enabled_at': '2026-12-08T02:00:00+00:00'}, ('pk', 'sk', 'enabled_by'))
E    +    where <function serving_digest at 0xf8a017bc17a0> = <module 'migration_routes' from '<scratch>/voc-datalake/scripts/workspaces/migration_routes.py'>.serving_digest
E    +    and   ('pk', 'sk', 'enabled_by') = <module 'migration_routes' from '<scratch>/voc-datalake/scripts/workspaces/migration_routes.py'>.PLUGIN_ROUTING_FIELDS
E    +  and   ['30514e0bf5b7b0c9acd285dad59632e5411be4728a13ee40d6c0418c8a4d1cb4', '4ec9462bcf813b0e2a6ec373c223f06afdf9d1c176994b4ffa4df1cd40c79ec3'] = <function unpacked_digests at 0xf8a017bc1bc0>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#serving#plugins#000000', 'route': 'plugins', 'page': Decimal('0'), ...})
E    +    where <function unpacked_digests at 0xf8a017bc1bc0> = <module 'migration_routes' from '<scratch>/voc-datalake/scripts/workspaces/migration_routes.py'>.unpacked_digests
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_plugins.py::test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **tests_item**: a plugin row matches its record, and the same row with a new `enabled_at` (re-enabled during the hold) does not.
- **real_path**: the route's own `route_plugins` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's (and another workspace's) plugin rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
