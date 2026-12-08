---
item: 7.466.01
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
digest: 55c1e3a9b943050ababc1ecbd0f38c449613944162acb0515701807b2f7d5759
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
```

Every run below is this command, run from the root of a scratch tree checked out at f8fa1920e (the train's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every error of the GET is taken for an archived object. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -335,2 +335,2 @@
-        if _error_code(error) == 'InvalidObjectState':
-            raise ObjectArchived(family, 1) from error
+        if True:
+            raise ObjectArchived(family, 1) from error
```

## Red

```
_______________ test_any_other_error_of_the_get_goes_up_as_it_is _______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:336: in get_object
    raise ClientError({'Error': {'Code': 'AccessDenied'}}, 'GetObject')
E   botocore.exceptions.ClientError: An error occurred (AccessDenied) when calling the GetObject operation: Unknown

The above exception was the direct cause of the following exception:
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:340: in test_any_other_error_of_the_get_goes_up_as_it_is
    script.objects.read_listed(Denied(), IMPORT, 'processed', listed)
<scratch>/voc-datalake/scripts/workspaces/migration_objects.py:345: in read_listed
    body = _listed_version(s3, bucket, family, listed)['Body']
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migration_objects.py:336: in _listed_version
    raise ObjectArchived(family, 1) from error
E   migration_objects.ObjectArchived: an object under processed/ cannot be copied (object_archived): stopped
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
============================== 1 failed in 0.69s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

## Reasons

- **tests_item**: any other error of the GET goes up as it is.
- **real_path**: the migration copy's own steps (`scripts/workspaces/migrate_copy.py`, `migration_objects.py`) over moto's S3, an S3 stand-in where the test makes a GET answer `InvalidObjectState` or another error.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
