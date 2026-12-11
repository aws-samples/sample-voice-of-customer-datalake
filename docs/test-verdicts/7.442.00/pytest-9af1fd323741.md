---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it
digest: b10f772d2fd0aaa226896f4d2252e8414a606fe95be739b4a7fe7c4bb97528b5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A pointed-to session is counted as stamped but never written. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -435,1 +435,1 @@
-               counts, serving, apply=apply)
+               counts, serving, apply=False)
```

## Red

```
_ test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it _
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py:77: in test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it
    assert (row.get('workspace_id'), row.get('transcript')) == (WS, 'a talk')
E   AssertionError: assert (None, 'a talk') == ('ws_01JC3Q8Z...D8', 'a talk')
E     
E     At index 0 diff: None != 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it
============================== 1 failed in 0.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_a_session_default_points_to_is_stamped_with_its_id_and_default_releases_it
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

- **tests_item**: the one session default points to that names no workspace is stamped default's (its transcript unchanged), and default's hard delete releases it then, not before.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
