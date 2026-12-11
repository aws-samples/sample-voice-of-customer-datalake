---
item: 7.338.00
test: voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_workspace_delete_whose_audit_row_fails_after_the_mark_says_so_in_the_log
digest: f922c99e157b75ae4fb9afb5ee50011e8e4d1049d983450e61cf446d3069bc32
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_workspace_delete_whose_audit_row_fails_after_the_mark_says_so_in_the_log
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

A delete that marked its registry row and then failed its audit row logs nothing of it (the base).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1761,7 +1761,7 @@
                            actor=actor, reason=RESUMED_DELETE_RECORD_REASON if resumed else None,
                            deleted_at=(now_iso(began) if began else UNKNOWN_DELETE_TIME) if resumed else None)
     except Exception:
-        if marked and workspace is not None:
+        if not marked and workspace is not None:
             # The mark is down: the project is hidden from the export and the adoption roll-up, and nothing is
             # deleted or recorded until a retry (which writes the row with the resumed reason). Said, so an
             # operator sees the state. (A project with no registry row is hidden from nothing: the error alone.)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py F      [100%]
voc-datalake/lambda/api/test/test_project_delete_finished_race.py:223: in test_a_workspace_delete_whose_audit_row_fails_after_the_mark_says_so_in_the_log
E   AssertionError: Expected 'exception' to be called once. Called 0 times.
FAILED voc-datalake/lambda/api/test/test_project_delete_finished_race.py::test_a_workspace_delete_whose_audit_row_fails_after_the_mark_says_so_in_the_log
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_finished_race.py .      [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace delete whose audit row fails after the mark says so in the log.
- **Real path.** The real routes and jobs (`api/projects.py`, the scrapers and source-profile saves, `jobs/retention/participants.py`) over moto tables, Cognito and the model stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a delete that marked its registry row and then failed its audit row logs nothing of it (the base)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.338.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.338.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.338.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
