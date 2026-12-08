---
item: 7.467.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
digest: 390cf2f36a0e23d06d73c1d4d56c51f286820402906603234869ad3dc18d3c18
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
sha: f8fa1920e
tree: fd6b01208b4172fbde31b73924fdbfb02c1d65ad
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The tombstone's digest is of its family alone. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2869,1 +2869,1 @@
-    text = json.dumps({name: str(value) for name, value in source.items()}, sort_keys=True, separators=(',', ':'))
+    text = family
```

## Red

```
_ test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:662: in test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
    assert set(_tombstones_of(deployment)) == {named(first), named(CONVERSATION_TWO)}
E   AssertionError: assert {'MIGRATION#t...ddbf1fb5cb2e'} == {'MIGRATION#t...6f824f8b8be5'}
E     
E     Extra items in the left set:
E     'MIGRATION#tombstone#conversations#1914c05fd862e6519f6450deca1594681afc55e41b1d50f84159ddbf1fb5cb2e'
E     Extra items in the right set:
E     'MIGRATION#tombstone#conversations#7e8311a33787b59610f84130d0aa6e2c8b8d2ea8642d688440ba052e0157ad5e'
E     'MIGRATION#tombstone#conversations#cba649cc3a8449050921208fc409ea95c3f4b070f59f3d7a88336f824f8b8be5'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
============================== 1 failed in 1.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
============================== 1 passed in 1.41s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **tests_item**: two gone conversations leave two tombstones, each named by the keyed digest of its own source.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies, their listings and voc-workspaces' tombstones.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
