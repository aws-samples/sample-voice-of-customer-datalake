---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_every_session_that_serves_default_is_recorded_and_the_record_closed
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_every_session_that_serves_default_is_recorded_and_the_record_closed
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A route's page record digests the tokens' fields, whatever the route. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -270,1 +270,1 @@
-                store.put_record(serving_record(ws, route.name, page, serving, key, route.fields))
+                store.put_record(serving_record(ws, route.name, page, serving, key))
```

## Red

```
___ test_every_session_that_serves_default_is_recorded_and_the_record_closed ___
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py:105: in test_every_session_that_serves_default_is_recorded_and_the_record_closed
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected
E   AssertionError: assert ['7ea93f1664e...6951a02de306'] == ['2b730f453d9...36b424c04f72']
E     
E     At index 0 diff: '7ea93f1664e4bda78dcc956fcf34b1aeb9e14c8942b9e1237d358bd5d97891ca' != '2b730f453d9f344de1166bd634a5202f441218e8f901f15fa002af4268eb5c87'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_every_session_that_serves_default_is_recorded_and_the_record_closed
============================== 1 failed in 0.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_every_session_that_serves_default_is_recorded_and_the_record_closed
============================== 1 passed in 0.82s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

## Reasons

- **tests_item**: one page record and a done closing record; the record's digests are those of the two serving sessions' routing fields.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
