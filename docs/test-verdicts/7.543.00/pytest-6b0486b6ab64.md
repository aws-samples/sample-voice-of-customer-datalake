---
item: 7.543.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_an_avatar_record_a_stopped_run_left_pending_is_settled_by_the_rerun
digest: df977d96db000bd25562cbc308df2158f474427ad8009d8df0c450e62aa9672f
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

3h-M3, M3's delta for the projects (7.570.00, landed as 7.543.00; voc-lead's 09:15 calls 2, 3, 4 and 7): a gone
project row is judged by `_project_row_gone`. A project's link to a list or a person goes in any state; a `META` or
`PROJECT_IDS` row stops M3 (`projects#not_a_route`); a finished delete takes every other copy with its tombstone (a
comment series' list row only once the deployment's series partition is empty, after its threads); a delete under way
stops M3 by name (`delta_project_deleting`); a live project's gone row counts only through a child's own route
(document, unmanaged revision, persona, product document, comment thread, the series' `SHARE` pointer), else it stops
M3. Objects go first with a contentless record, a stopped run's pending record settled by the rerun; each row is
judged again before its delete, and the copy must be the migration's own at its own key.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_an_avatar_record_a_stopped_run_left_pending_is_settled_by_the_rerun
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 42 tree (90e5b3a68) with its landing fix (voc-lead's 14:40: the two test files `test_migrate_copy_delta_projects.py` and `test_comment_series_listed.py` as in voc-mp-work's working tree). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A project persona's pending avatar records are looked for under the company persona library's records, so a stopped run's pending record of the project is never settled.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4605,7 +4605,7 @@
         there, ws, store.raw_bucket_name())]
     if kind == 'project' and project is not None and rest.startswith(row_objects.PERSONA_SK_PREFIX):
         tag, avatars, listed = _project_avatars(store, ws, project, there, run[3])
-        for _ in _settled_pending(store, ws, tag, listed, run[3], family=PROJECTS):
+        for _ in _settled_pending(store, ws, tag, listed, run[3]):
             counts[counted] = counts.get(counted, 0) + 1
             noted()
         tagged += [(move, tag) for move in avatars]
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py:398: in test_an_avatar_record_a_stopped_run_left_pending_is_settled_by_the_rerun
E   AssertionError: assert ('ready', {'p...ts': 1}, None) == ('ready', {'p...projects': 1})
E     
E     At index 2 diff: None != {'projects': 1}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py::test_an_avatar_record_a_stopped_run_left_pending_is_settled_by_the_rerun
========================= 1 failed, 1 warning in 1.68s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.60s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_projects.py .    [100%]
========================= 1 passed, 1 warning in 1.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: After the stop, the rerun is ready with deleted {'projects': 1} and objects_deleted {'projects': 1}, the record 'deleted'.
- **real_path**: the migration copy's own delta-gone step for the projects (`scripts/workspaces/migrate_copy.py`, `_project_row_gone` and its applies) in M3's delta pass, through the store's real wiring on moto with a versioned bucket.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.543.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.543.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
