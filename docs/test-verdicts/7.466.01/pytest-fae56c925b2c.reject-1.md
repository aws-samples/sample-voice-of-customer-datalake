---
item: 7.466.01
test: voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
digest: 1810b67ab3b190483712dac206b6a709efd949b07b0b315f91547553984b46d1
verdict: REJECT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: false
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

The recorded break replayed on this tree. The test is red by a crash, NOT at its own assertion:

```
_______________ test_any_other_error_of_the_get_goes_up_as_it_is _______________
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:468: in get_object
    raise ClientError({'Error': {'Code': 'AccessDenied'}}, 'GetObject')
E   botocore.exceptions.ClientError: An error occurred (AccessDenied) when calling the GetObject operation: Unknown

The above exception was the direct cause of the following exception:
voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py:472: in test_any_other_error_of_the_get_goes_up_as_it_is
    script.objects.read_listed(Denied(), IMPORT, 'processed', listed)
voc-datalake/scripts/workspaces/migration_objects.py:374: in read_listed
    body = _listed_version(s3, bucket, family, listed)['Body']
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
voc-datalake/scripts/workspaces/migration_objects.py:365: in _listed_version
    raise ObjectArchived(family, 1) from error
E   migration_objects.ObjectArchived: an object under processed/ cannot be copied (object_archived): stopped
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py::test_any_other_error_of_the_get_goes_up_as_it_is
============================== 1 failed in 0.44s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.40s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_s3_prefixes.py .       [100%]

============================== 1 passed in 0.40s ===============================
```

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

## Why REJECT (train 47 (A), voc-eval3/1, at 688a5a0a4)

- **fails_on_break (false): no break of the rule is red at the test's own assertion.** The Red above is the recorded Break's replay, a crash (`botocore.exceptions.ClientError: An error occurred (AccessDenied) when calling the GetObject operation: Unknown`), which my re-record of 07:3x wrongly took as red (voc-lead 07:46). Every break of the rule (any error of the GET taken for an archived object) raises ObjectArchived from the AccessDenied ClientError, which pytest.raises(ClientError) lets go up as an unexpected exception (the chained ClientError its first E line); the only change that would give 'DID NOT RAISE' swallows the error, a different rule (not 'taken for an archived object').
- **The test-shape fix (for the item's author; the behaviour is unchanged):** with pytest.raises(Exception) as raised: script.objects.read_listed(Denied(), IMPORT, 'processed', listed); then assert type(raised.value) is ClientError (the assertion reports the ObjectArchived it got).
