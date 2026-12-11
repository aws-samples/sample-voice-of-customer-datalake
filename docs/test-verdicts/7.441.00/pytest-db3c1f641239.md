---
item: 7.441.00
test: voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_a_token_used_during_the_hold_still_matches_its_record
digest: e601a3d1b94499c06db8de095ebd47af824832d1be55ca3217e520bc71ba7db0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_a_token_used_during_the_hold_still_matches_its_record
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A serving row's digest is of the whole row. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -247,1 +247,1 @@
-    return copier.keyed_digest(key, copier.canonical({name: row[name] for name in fields if name in row}))
+    return copier.keyed_digest(key, copier.canonical(dict(row)))
```

## Red

```
__________ test_a_token_used_during_the_hold_still_matches_its_record __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py:109: in test_a_token_used_during_the_hold_still_matches_its_record
    assert routes.serving_digest(KEY, used) in routes.unpacked_digests(record)
E   AssertionError: assert '3fa80368025dced1bc903bcbc0c6e374a6f09e78597627980f63b10fc3564522' in ['2976f954bc5cdd4781f814db301a3f66bfd807c8275af18a7422e83b295162b4', '7f3caf7cfd3ee08a8a85d3e6018abd236be9d090a821d7c8...787a835b1848ef9a39de405b22d217aac7b6161c4a572cde4', 'fc6a0451796b1f62c561d76f516b63ad0a27be7999474c23c82025693d6347d3']
E    +  where '3fa80368025dced1bc903bcbc0c6e374a6f09e78597627980f63b10fc3564522' = <function serving_digest at 0xe4de02b812d0>(b'kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk', {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#mt_a1', 'secret_hash': 'h1', 'created_by': 'sub-ada', ...})
E    +    where <function serving_digest at 0xe4de02b812d0> = <module 'migration_routes' from '<scratch>/voc-datalake/scripts/workspaces/migration_routes.py'>.serving_digest
E    +  and   ['2976f954bc5cdd4781f814db301a3f66bfd807c8275af18a7422e83b295162b4', '7f3caf7cfd3ee08a8a85d3e6018abd236be9d090a821d7c8...787a835b1848ef9a39de405b22d217aac7b6161c4a572cde4', 'fc6a0451796b1f62c561d76f516b63ad0a27be7999474c23c82025693d6347d3'] = <function unpacked_digests at 0xe4de02b816f0>({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#serving#tokens#000000', 'route': 'tokens', 'page': Decimal('0'), ...})
E    +    where <function unpacked_digests at 0xe4de02b816f0> = <module 'migration_routes' from '<scratch>/voc-datalake/scripts/workspaces/migration_routes.py'>.unpacked_digests
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_a_token_used_during_the_hold_still_matches_its_record
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_tokens.py::test_a_token_used_during_the_hold_still_matches_its_record
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

## Reasons

- **tests_item**: a token used during the hold (its `last_used_at` and rate counters rewritten) still matches its record; a change of its scope does not.
- **real_path**: the route's own `route_tokens` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding the test's tokens and grants.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
