---
item: 7.437.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over
digest: 5e9ecab20f831999b69d964a690a4b8f4a39206f9f91cdcf732374e8b6f6bd05
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The put's condition no longer holds the copy's `migrated_from`. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3074,3 +3074,3 @@
-    return _put_if(table, copied, '#at = :at AND #from = :from',
-                   {'#at': copier.MIGRATED_AT, '#from': copier.MIGRATED_FROM},
-                   {':at': there[copier.MIGRATED_AT], ':from': there[copier.MIGRATED_FROM]})
+    return _put_if(table, copied, '#at = :at AND (#from = :from OR #from <> :from)',
+                   {'#at': copier.MIGRATED_AT, '#from': copier.MIGRATED_FROM},
+                   {':at': there[copier.MIGRATED_AT], ':from': there[copier.MIGRATED_FROM]})
```

## Red

```
_____ test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py:168: in test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', STEP)
E   AssertionError: assert ('ready', None, None) == ('refused', '...', 'settings')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over
============================== 1 failed in 1.33s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 1.22s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **tests_item**: a copy whose `migrated_from` is not the one read refuses the family (`family_differs`) and stays.
- **real_path**: the migration copy's own settings step (`scripts/workspaces/migrate_copy.py`, run through the script's own wiring, its store `store_for` on moto) with `Store.delta` set to the freeze's pass, as M3's runner will.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
