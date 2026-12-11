---
item: 7.438.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy
digest: 75090134a72d52319c9689c35a60e5c11afc17f9c6c77c5005442c344c13039e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy
```

Every run below is this command, run from the root of a scratch tree checked out at 296ec03c9 (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every write is one put, whatever its size. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -473,1 +473,1 @@
-    if data is not None or size <= SINGLE_PUT_MAX:
+    if True:
```

## Red

```
_ test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py:205: in test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy
    assert [(done.get('IfMatch'), 'IfNoneMatch' in done) for done in s3.completions] == [(there, False)]
E   assert [] == [('"66fa5a6a4...9d3"', False)]
E     
E     Right contains one more item: ('"66fa5a6a44b8a16784a6b12f2cc039d3"', False)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy
============================== 1 failed in 0.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_delta_objects.py::test_a_large_changed_row_object_goes_again_as_a_multipart_upload_on_the_copy
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

## Reasons

- **tests_item**: a large changed row object goes again as a multipart upload completed with `If-Match` on the copy, never `If-None-Match`.
- **real_path**: the migration copy's own object walks and row-object copy (`migrate_copy.py`, `migration_objects.py`, `migration_row_objects.py`) on moto's raw bucket, an S3 stand-in where the test reads each put's condition, as M3's delta pass runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
