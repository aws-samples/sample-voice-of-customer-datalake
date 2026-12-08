---
item: 7.460.00
test: voc-datalake/lambda/shared/test/test_migration_mark.py::test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_mark.py::test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The mark's read asks for one more attribute than the grant allows. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/migration_mark.py
+++ b/voc-datalake/lambda/shared/migration_mark.py
@@ -33,2 +33,2 @@
-    ws = (consistent_item(workspaces, MARK_KEY, MARK_READ_ATTRIBUTES) or {}).get(MIGRATED_TO)
-    return ws if isinstance(ws, str) and is_workspace_id(ws) else None
+    ws = (consistent_item(workspaces, MARK_KEY, (*MARK_READ_ATTRIBUTES, 'release')) or {}).get(MIGRATED_TO)
+    return ws if isinstance(ws, str) and is_workspace_id(ws) else None
```

## Red

```
_ test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows _
<scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py:88: in test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows
    assert sorted(sent['ExpressionAttributeNames'].values()) == sorted(MARK_READ_ATTRIBUTES)
E   AssertionError: assert ['migrated_to...elease', 'sk'] == ['migrated_to', 'pk', 'sk']
E     
E     At index 2 diff: 'release' != 'sk'
E     Left contains one more item: 'sk'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py::test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_mark.py::test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

## Reasons

- **tests_item**: the mark is read strongly consistent, by its key, projected to `MARK_READ_ATTRIBUTES`.
- **real_path**: the shared `migrating_default` and `marked_workspace` (`lambda/shared/platform_workspaces.py`, `migration_mark.py`) over moto's voc-workspaces holding the default slug, its META, the mark and the freeze row (or a stand-in recording each read).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
