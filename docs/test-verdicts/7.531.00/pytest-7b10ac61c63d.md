---
item: 7.531.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_refused_owner_read_stops_m3_by_its_name_and_nothing_goes
digest: b8444473598ebc1571198b698c27f2251d57ccf71c2221cc6c6c32740c352fc6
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

3h-M3, M3's delta for company personas (7.559.00, landed as 7.531.00; voc-lead's 09:36 12-09 (3)): a gone persona's avatars' copies
go first, then its row, as the deployment's own persona delete sweeps its folder; every key in default's avatars folder
of the persona (at most 100) is judged by its newest version's owner stamp, all read before the first delete: stamped
as the library's (or markers alone) deleted with every version and recorded contentless, another project's or none
kept; a refused HEAD stops M3 by name; a gone `META` or a malformed persona row stops M3; M3 never reads or touches the
deployment's own objects for personas. With f949d4a93's delta test world built from the walk.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_refused_owner_read_stops_m3_by_its_name_and_nothing_goes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 39 tree (b00a9ee68), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A HEAD refused with the bare '403' code (as S3 answers a HEAD, no body) is no longer taken for a refusal and goes up as an S3 error. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -436,7 +436,7 @@
         head = s3.head_object(Bucket=bucket, Key=key, VersionId=version)
     except ClientError as error:
         status = error.response.get('ResponseMetadata', {}).get('HTTPStatusCode')
-        if status == 403 or error.response.get('Error', {}).get('Code') in ('AccessDenied', '403'):
+        if status == 403 or error.response.get('Error', {}).get('Code') == 'AccessDenied':
             raise engine.ObjectRefused(family, AVATAR_OWNER_REFUSED) from error
         raise
     owner = (head.get('Metadata') or {}).get(AVATAR_OWNER_METADATA_KEY)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py:168: in test_a_refused_owner_read_stops_m3_by_its_name_and_nothing_goes
E   AssertionError: assert ('error', None, None) == ('refused', '...any_personas')
E     
E     At index 0 diff: 'error' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py::test_a_refused_owner_read_stops_m3_by_its_name_and_nothing_goes
========================= 1 failed, 1 warning in 1.34s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py .    [100%]
========================= 1 passed, 1 warning in 1.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py .    [100%]
========================= 1 passed, 1 warning in 1.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_personas.py .    [100%]
========================= 1 passed, 1 warning in 1.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A refused owner read stops M3 refused/avatar_owner_refused/company_personas, nothing deleted.
- **real_path**: the migration copy's own delta-gone step for the company personas (`scripts/workspaces/migrate_copy.py`) and its object reads and deletes (`scripts/workspaces/migration_row_objects.py`), on moto with a versioned bucket; for the delta world's own test, `lambda/shared/test/delta_world.py`.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
