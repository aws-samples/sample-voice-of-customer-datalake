---
item: 7.449.01
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_sources_read_is_strongly_consistent_by_its_tables_keys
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_sources_read_is_strongly_consistent_by_its_tables_keys
```

Every run below is this command, run from the root of a scratch tree checked out at a38210c7d (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A source's read is eventually consistent. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3464,1 +3464,1 @@
-    return table.get_item(Key={name: item[name] for name in keys}, ConsistentRead=True).get('Item')
+    return table.get_item(Key={name: item[name] for name in keys}, ConsistentRead=False).get('Item')
```

## Red

```
________ test_a_sources_read_is_strongly_consistent_by_its_tables_keys _________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:269: in test_a_sources_read_is_strongly_consistent_by_its_tables_keys
    assert table.calls == [('get_item', {'Key': {'source': 'webscraper#k1'}, 'ConsistentRead': True})]
E   AssertionError: assert [('get_item',...ead': False})] == [('get_item',...Read': True})]
E     
E     At index 0 diff: ('get_item', {'Key': {'source': 'webscraper#k1'}, 'ConsistentRead': False}) != ('get_item', {'Key': {'source': 'webscraper#k1'}, 'ConsistentRead': True})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_sources_read_is_strongly_consistent_by_its_tables_keys
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_a_sources_read_is_strongly_consistent_by_its_tables_keys
============================== 1 passed in 0.50s ===============================
```

```
============================== 1 passed in 0.47s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

- **tests_item**: a source is read by its table's own keys, strongly consistent.
- **real_path**: the migration copy's own scan and read helpers (`scripts/workspaces/migrate_copy.py` `scan_default_page`, `scan_page`, `read_item`) on a table stand-in that records each call's arguments.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree fd6b0120 at f8fa1920e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
