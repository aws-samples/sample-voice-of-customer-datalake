---
item: 7.463.00
test: voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_its_report_never_holds_a_saved_links_secret_or_address
digest: fd96f7f384a71655c68b2747267395e6aeed66c882b4606f7d8e6ea72bf55a0c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_its_report_never_holds_a_saved_links_secret_or_address
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The drop reads the rows' `link` and counts them by their content (two hunks). In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -679,1 +679,1 @@
-        rows, cursor = store.query_control(f'WS#{ws}', SAVED_LINK_SK_PREFIX, ('pk', 'sk'), cursor)
+        rows, cursor = store.query_control(f'WS#{ws}', SAVED_LINK_SK_PREFIX, ('pk', 'sk', 'link'), cursor)
@@ -681,2 +681,3 @@
-            counts['read'] += 1
-            if apply and store.delete_control({'pk': str(row['pk']), 'sk': str(row['sk'])}, SAVED_LINK_ATTRIBUTE):
+            counts['read'] += 1
+            counts[str(row)] = 1
+            if apply and store.delete_control({'pk': str(row['pk']), 'sk': str(row['sk'])}, SAVED_LINK_ATTRIBUTE):
```

## Red

```
_________ test_its_report_never_holds_a_saved_links_secret_or_address __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py:121: in test_its_report_never_holds_a_saved_links_secret_or_address
    assert 'reviewer@example.com' not in text
E   assert 'reviewer@example.com' not in '{\'route\':...m\']}}}": 1}'
E     
E     'reviewer@example.com' is contained here:
E       mails': ['reviewer@example.com']}}}": 1, "{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#docshare#shr_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb', 'link': {'secret_hash': 'h-b', 'audience': {'emails': ['reviewer@example.com']}}}": 1, "{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#docshare#shr_cccccccccccccccccccccccccccccccc', 'link': {'secret_hash': 'h-c', 'audience': {'emails': ['reviewer@example.com']}}}": 1}
E     ?           ++++++++++++++++++++
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_its_report_never_holds_a_saved_links_secret_or_address
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_drop_links.py::test_its_report_never_holds_a_saved_links_secret_or_address
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **tests_item**: the drop's report holds neither a reviewer's address nor a link's secret.
- **real_path**: the route module's own `drop_saved_links` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-workspaces, holding default's and another workspace's saved link rows beside other control rows.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
