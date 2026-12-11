---
item: 7.449.00
test: voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_is_not_a_whole_epoch_second_stops_the_route
digest: 0e41429f9cd9c6987754243338b6fe77ffdc257a6ed14f79eae025eacf2216e6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_is_not_a_whole_epoch_second_stops_the_route
```

Every run below is this command, run from the root of a scratch tree checked out at a38210c7d (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A link's ttl with a fraction is taken for a whole epoch second when the link is routed.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_routes.py b/voc-datalake/scripts/workspaces/migration_routes.py
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -615,7 +615,7 @@
             {name: value for name, value in link.items() if name not in COPY_KEY_FIELDS}:
         raise RouteStopped(LINK_COPY_DIFFERS)  # changed after M2 copied it: never served as it was
     ttl = link.get('ttl')
-    if isinstance(ttl, bool) or not isinstance(ttl, int | Decimal) or ttl <= 0 or ttl != int(ttl):
+    if isinstance(ttl, bool) or not isinstance(ttl, int | Decimal) or ttl <= 0:  # voc-eval break
         raise RouteStopped(LINK_TTL_MALFORMED)
     counts['routed'] += 1
     if not apply:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py F         [100%]
voc-datalake/lambda/shared/test/test_migration_routes_links.py:214: in test_a_link_whose_ttl_is_not_a_whole_epoch_second_stops_the_route
E   AssertionError: {'route': 'review-links', 'status': 'ready', 'outcome': 'would_route', 'read': 4, ...}
E   assert ('ready', None) == ('stopped', '...tl_malformed')
E     
E     At index 0 diff: 'ready' != 'stopped'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_routes_links.py::test_a_link_whose_ttl_is_not_a_whole_epoch_second_stops_the_route
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migration_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_routes_links.py .         [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a link whose `ttl` is 1.5 stops the route (`link_ttl_malformed`).
- **real_path**: the route's own `route_review_links` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-projects (the deployment's links, default's copies and registry) and voc-workspaces (the saved links and the record).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.449.00, for its own evaluator, voc-eval2: the carry moved this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 2 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
