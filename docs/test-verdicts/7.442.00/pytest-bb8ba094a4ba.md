---
item: 7.442.00
test: voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_the_session_read_never_returns_the_talk
digest: b10f772d2fd0aaa226896f4d2252e8414a606fe95be739b4a7fe7c4bb97528b5
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_the_session_read_never_returns_the_talk
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The session read also projects the transcript.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_routes.py b/voc-datalake/scripts/workspaces/migration_routes.py
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -735,7 +735,7 @@
                                           for index, held_value in enumerate(expect.values())}}))
 
     def read_from(target: Any, key: dict[str, str], fields: tuple[str, ...]) -> Row | None:
-        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
+        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields, 'transcript')))}
         item = target.get_item(Key=key, ConsistentRead=True, ProjectionExpression=', '.join(projected),
                                ExpressionAttributeNames=projected).get('Item')
         return dict(item) if item is not None else None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_voice.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_routes_voice.py:169: in test_the_session_read_never_returns_the_talk
E   AssertionError: assert {'pk', 'proje... 'transcript'} <= {'pk', 'proje...workspace_id'}
E     
E     Extra items in the left set:
E     'transcript'
FAILED voc-datalake/lambda/shared/test/test_migration_routes_voice.py::test_the_session_read_never_returns_the_talk
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `migration_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_voice.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_voice.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_voice.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a session row is read by its routing fields only.
- **real_path**: the route's own `route_voice_sessions` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects and voc-workspaces, holding default's registry, its projects' pointers and the session rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.442.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
