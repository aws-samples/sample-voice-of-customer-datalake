---
item: 7.467.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_only_a_pending_tombstone_is_ever_removed
digest: bc7171d5cc18a16a341c3507f133880283872a8afd4dd3cb9e4313633a76fa75
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_only_a_pending_tombstone_is_ever_removed
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted at train 32 by voc-eval2, the same rule's break on today's code: The earlier break (a confirmed tombstone removed too) now makes the test's own lookup raise KeyError; this one breaks the other half of the rule: a pending tombstone is never removed.)

A confirmed tombstone is removed too. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3782,2 +3782,2 @@
-    _delete_if(workspaces, {'pk': row['pk'], 'sk': row['sk']}, '#s = :pending', {'#s': 'state'},
-               {':pending': TOMBSTONE_PENDING})
+    _delete_if(workspaces, {'pk': row['pk'], 'sk': row['sk']}, '#s = :pending', {'#s': 'state'},
+               {':pending': 'never'})
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_only_a_pending_tombstone_is_ever_removed _________________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:854: in test_only_a_pending_tombstone_is_ever_removed
    assert (row['pk'], row['sk']) not in rows_by_key(deployment.workspaces)
E   AssertionError: assert ('WS#ws_01M9DASG68A4WAAH15NVS382YT', 'MIGRATION#tombstone#conversations#d') not in {('AUDIT#WS#ws_01M9DASG68A4WAAH15NVS382YT', '2026-12-09T12:00:00.712925+00:00#4036cd9173960abd'): {'pk': 'AUDIT#WS#ws_...YT', 'META'): {'pk': 'WS#ws_01M9DASG68A4WAAH15NVS382YT', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...}
E    +  where {('AUDIT#WS#ws_01M9DASG68A4WAAH15NVS382YT', '2026-12-09T12:00:00.712925+00:00#4036cd9173960abd'): {'pk': 'AUDIT#WS#ws_...YT', 'META'): {'pk': 'WS#ws_01M9DASG68A4WAAH15NVS382YT', 'sk': 'META', 'name': 'Default', 'slug': 'default', ...}, ...} = rows_by_key(dynamodb.Table(name='voc-workspaces'))
E    +    where dynamodb.Table(name='voc-workspaces') = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf93cd9052770>, meta=<function store_fo...'voc-agents'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-aggregates': dynamodb.Table(name='voc-aggregates')}).workspaces
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,717+0000","service":"test-shared","workspace_id":"ws_01M9DASG68A4WAAH15NVS382YT"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_only_a_pending_tombstone_is_ever_removed
============================== 1 failed in 0.87s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.81s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.75s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]

============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: a confirmed tombstone is never removed; a pending one is.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies, their listings and voc-workspaces' tombstones.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
