---
item: 7.460.00
test: voc-datalake/lambda/shared/test/test_migration_mark.py::test_a_mark_naming_another_workspace_reaches_nothing
digest: 6b0bb7fefe5d3fed0caf040f3acae3b401560e01ca6be15283e2ff4339fcfe1b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark.py::test_a_mark_naming_another_workspace_reaches_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Any mark, whatever it names, takes the guard's default for the migration's. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -225,1 +225,1 @@
-    return ws if marked_workspace(table) == ws and deployment_frozen(table) else None
+    return ws if marked_workspace(table) is not None and deployment_frozen(table) else None
```

## Red

```
_____________ test_a_mark_naming_another_workspace_reaches_nothing _____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py:67: in test_a_mark_naming_another_workspace_reaches_nothing
    assert migrating_default(workspaces) is None
E   AssertionError: assert 'ws_01M9ARCRYCSYF3NVYJD2QQT6HC' is None
E    +  where 'ws_01M9ARCRYCSYF3NVYJD2QQT6HC' = migrating_default(dynamodb.Table(name='voc-workspaces'))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py::test_a_mark_naming_another_workspace_reaches_nothing
============================== 1 failed in 0.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py::test_a_mark_naming_another_workspace_reaches_nothing
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: a mark naming another workspace than the guard's reaches nothing.
- **real_path**: the shared `migrating_default` and `marked_workspace` (`lambda/shared/platform_workspaces.py`, `migration_mark.py`) over moto's voc-workspaces holding the default slug, its META, the mark and the freeze row (or a stand-in recording each read).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
