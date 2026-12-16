---
item: 7.444.00
test: voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_one_form_a_page_records_each_page_and_closes_by_their_count
digest: a73c88aea8440154308f7f942eb3ca4468e12185e6a2dfea4192ff6f9036fbc7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_one_form_a_page_records_each_page_and_closes_by_their_count
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The closing record always names one page.

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -397,1 +397,1 @@
-                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
+                store.put_record(closing_record(ws, route.name, pages=1, done=True))  # voc-eval2 break
```

## Red

```
_______ test_one_form_a_page_records_each_page_and_closes_by_their_count _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py:144: in test_one_form_a_page_records_each_page_and_closes_by_their_count
    assert pages == len(AGGREGATE_ROWS) - 1
E   AssertionError: assert 1 == (6 - 1)
E    +  where 6 = len([{'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'sk': 'FORM#ff_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'name': 'E...', 'enabled': False}, {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#ff_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'name': 'Exit survey'}])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_one_form_a_page_records_each_page_and_closes_by_their_count
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_forms.py::test_one_form_a_page_records_each_page_and_closes_by_their_count
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

## Reasons

- **tests_item**: with one form a page, five page records (two serving default) closed by a count of 5.
- **real_path**: the route's own `route_forms` (`scripts/workspaces/migration_routes.py`, loaded as the runner loads it) over its own `dynamodb_store` on moto's voc-aggregates (default's copied forms) and voc-workspaces (their lookups); its clock the test's.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.444.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Refitted** by voc-eval2/1 at dd2bfd2a0: the Break above is the earlier one's rule on train 62's code (the closing record moved into _walk (line 397)); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
