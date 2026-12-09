---
item: 7.467.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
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
@@ -3228,1 +3228,1 @@
-    text = json.dumps({name: str(value) for name, value in source.items()}, sort_keys=True, separators=(',', ':'))
+    text = family
```

## Red

```
_ test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:883: in test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
    assert set(_tombstones_of(deployment)) == {named(first), named(CONVERSATION_TWO)}
E   AssertionError: assert {'MIGRATION#t...7332f8c05d1c'} == {'MIGRATION#t...866ac68959d8'}
E     
E     Extra items in the left set:
E     'MIGRATION#tombstone#conversations#eb4babcbe883291050bd5a53105ed5df1e85603257276bae3c0c7332f8c05d1c'
E     Extra items in the right set:
E     'MIGRATION#tombstone#conversations#fd15a5fcf25246d062f375eff4eb0a6572b1673be45919a95b0c866ac68959d8'
E     'MIGRATION#tombstone#conversations#78fbffefb1ce3a540d77141eddeece04ec45854df5914c51a99951763f18c5f2'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
============================== 1 failed in 1.05s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source
============================== 1 passed in 1.44s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

```
============================== 1 passed in 1.47s ===============================
```

## Reasons

- **tests_item**: two gone conversations leave two tombstones, each named by the keyed digest of its own source.
- **real_path**: the migration copy's own `delta-gone` step and its apply (`scripts/workspaces/migrate_copy.py`, through the script's own wiring and `store_for` on moto) in a delta pass, over default's copies, their listings and voc-workspaces' tombstones.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree ef03e128 at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
