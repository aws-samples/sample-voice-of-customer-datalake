---
item: 7.467.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_delete_leaves_no_tombstone
digest: 38875d57749f1e727cb7d6c4948e60008b3e90d9d74a30eb81d4f45cab51053d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_delete_leaves_no_tombstone
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A refused delete keeps its pending tombstone. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3316,2 +3316,0 @@
-            if tombstone is not None:
-                store.drop_pending_tombstone(tombstone)
```

## Red

```
__________________ test_a_refused_delete_leaves_no_tombstone ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:784: in test_a_refused_delete_leaves_no_tombstone
    assert not _tombstones_of(deployment)
E   AssertionError: assert not {'MIGRATION#tombstone#conversations#19137f140362d26a7f48ae47457a632f0a03787f968046f1ff16b80393caa717': {'pk': 'WS#ws_0...26a7f48ae47457a632f0a03787f968046f1ff16b80393caa717', 'family': 'conversations', 'holder': 'migration-m3-abc123', ...}}
E    +  where {'MIGRATION#tombstone#conversations#19137f140362d26a7f48ae47457a632f0a03787f968046f1ff16b80393caa717': {'pk': 'WS#ws_0...26a7f48ae47457a632f0a03787f968046f1ff16b80393caa717', 'family': 'conversations', 'holder': 'migration-m3-abc123', ...}} = _tombstones_of(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf34aab3528d0>, meta=<function store_fo...'voc-agents'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-aggregates': dynamodb.Table(name='voc-aggregates')}))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_delete_leaves_no_tombstone
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_refused_delete_leaves_no_tombstone
============================== 1 passed in 1.13s ===============================
```

```
============================== 1 passed in 1.43s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

## Reasons

- **tests_item**: a refused delete stops the family (`family_differs`) and leaves no tombstone.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies, their listings and voc-workspaces' tombstones.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
