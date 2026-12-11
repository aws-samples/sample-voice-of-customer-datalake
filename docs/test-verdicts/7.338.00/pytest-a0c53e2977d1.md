---
item: 7.338.00
test: voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_two_first_workspace_runs_mark_the_registry_with_the_fence_that_landed_first
digest: 3912f513a2b505e687a7411e0a9e11f26e84c5a99bbc1137fc290d4d2e0f8b87
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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

7.324.00 to 7.330.00's deferred follow-ups, fixes only: a workspace project delete's registry mark takes the start its fence kept (META read again after the fence), and a delete that marked the registry and then could not write its audit row says so in the log; an ask's erasure record says `deidentified_at`, never `deleted_at`; the source id `asks`, the partition of those records, is reserved for a new source profile and a new scraper.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_two_first_workspace_runs_mark_the_registry_with_the_fence_that_landed_first
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

The registry's mark takes this run's own read of META, not the start the fence kept (the base).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1726,7 +1726,7 @@
         # the delete's start as META keeps it (the fence's ``if_not_exists``): a resumed delete's first run's, or,
         # when two first runs race, the run whose fence landed first, so META is read again after the fence.
         fenced = projects_table.get_item(Key=meta_key, ConsistentRead=True).get('Item') or {}
-        marked = _mark_registry_row_deleted(project_id, fenced.get(PROJECT_DELETION_ATTRIBUTE) or now,
+        marked = _mark_registry_row_deleted(project_id, meta.get(PROJECT_DELETION_ATTRIBUTE) or now,
                                             workspace=workspace)
     # The audit row at the decision (7.199.00): after the fence, before any sweep, once only (``record_delete_once``,
     # a deterministic key). A delete that cannot write it stops with nothing deleted; one that stops later has its
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py F      [100%]
voc-datalake/lambda/api/test/test_project_delete_finished_race.py:210: in test_two_first_workspace_runs_mark_the_registry_with_the_fence_that_landed_first
E   AssertionError: assert ('2026-12-11T...:59:00+00:00') == ('2026-11-20T...:59:00+00:00')
E     
E     At index 0 diff: '2026-12-11T12:00:00.803486+00:00' != '2026-11-20T09:59:00+00:00'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_two_first_workspace_runs_mark_the_registry_with_the_fence_that_landed_first
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Two first workspace runs mark the registry with the fence that landed first.
- **Real path.** The real routes and jobs (`api/projects.py`, the scrapers and source-profile saves, `jobs/retention/participants.py`) over moto tables, Cognito and the model stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the registry's mark takes this run's own read of META, not the start the fence kept (the base)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.338.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.338.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
