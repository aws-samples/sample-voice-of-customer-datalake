---
item: 7.466.01
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
digest: 82a8779b269aec5a7251bbf42e138875ec93d21bc306d16b0b9abef9fd7850c1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 48 tree at 6e6183324 with its landing fix staged (tree efe02c90). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Every error of the GET is taken for an archived object. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_objects.py b/voc-datalake/scripts/workspaces/migration_objects.py
--- a/voc-datalake/scripts/workspaces/migration_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_objects.py
@@ -361,7 +361,7 @@
     except Exception as error:
         if _error_code(error) in ('PreconditionFailed', '412', 'NoSuchKey', '404'):
             raise ObjectChanged(family) from error
-        if _error_code(error) == 'InvalidObjectState':
+        if True:
             raise ObjectArchived(family, 1) from error
         raise
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:478: in test_any_other_error_of_the_get_goes_up_as_it_is
E   AssertionError: the denied GET came up as ObjectArchived
E   assert <class 'migration_objects.ObjectArchived'> is <class 'botocore.exceptions.ClientError'>
E    +  where <class 'migration_objects.ObjectArchived'> = type(ObjectArchived('an object under processed/ cannot be copied (object_archived): stopped'))
E    +    where ObjectArchived('an object under processed/ cannot be copied (object_archived): stopped') = <ExceptionInfo ObjectArchived('an object under processed/ cannot be copied (object_archived): stopped') tblen=3>.value
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migration_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: any other error of the GET goes up as it is.
- **real_path**: the migration copy's own steps (`scripts/workspaces/migrate_copy.py`, `migration_objects.py`) over moto's S3, an S3 stand-in where the test makes a GET answer `InvalidObjectState` or another error.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged), taken for voc-eval2 (voc-lead's 12:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged on its rewrite** by voc-eval2/1 at train 48's 6e6183324 (7.561.00): the test was REJECTed (pytest-fae56c925b2c.reject-1.md) because no break of its rule was red at its own assertion; 7.561.00 rewrote it to the shape fix that record named. The Break above is that record's, and the Red and Green are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 48 (at 6e6183324) as 7.466.01, taken for voc-eval (voc-lead's 11:09: train 48's records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
