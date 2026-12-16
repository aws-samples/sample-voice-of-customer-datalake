---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_of_a_project_the_deployment_deleted_refuses[True-a-deleted-status]
digest: 7ff4482435f0f425c858de1bc4689fd6df69ea94057e861ced7df0389e39ea27
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_of_a_project_the_deployment_deleted_refuses[True-a-deleted-status]'
```

## Break

The Break of its REJECT record (`pytest-ad1c91e2de3b.reject-1.md`): the same rule broken, which the rewritten test now reports at its own assertion.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -2423,7 +2423,7 @@
     """Whether the deployment deleted ``project``: its ``META`` a tombstone (shared/project_writes.py
     ``is_project_tombstone``), or gone."""
     meta = store.read_source(PROJECTS_TABLE, project_meta_key(project, workspace=None))  # deployment: the source's
-    return meta is None or is_project_tombstone(dict(meta))
+    return meta is None  # voc-eval3 break
 
 
 def _links_read(step: str, guard: PageGuard) -> link_rules.LinkState | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:171: in test_a_link_of_a_project_the_deployment_deleted_refuses
E   AssertionError: {'status': 'ready', 'step': 'docshares', 'applied': True, 'checked_at': '2026-12-15T12:00:00.764292+00:00', ...}
E   assert ('ready', None, None) == ('refused', '..., 'docshares')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_of_a_project_the_deployment_deleted_refuses[True-a-deleted-status]
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A deleted project's links (its id stays registered) are never copied into default, where M3 would route their ids: the step refuses until scripts/projects/sweep_deleted_project_reviews.py has removed them. This case: `True-a-deleted-status`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 20's frozen sha (23b785e67) with its two staged landing fixes (tree a3dcd59f): the entry moved with 7.421.00's and the fixes' edits; the verdict's own break replayed (the step's report the opposite outcome, red on the test's own assert line) The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.410.00, after its REJECT (voc-eval3/1): 7.559.00 (6c8e54508) rewrote the test to that record's named fix. On the record's own Break the test is now red at its own assertion, inside the test function (the innermost frame), not in a helper; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which hold for the rewritten test.
- **Re-recorded** by voc-eval/248 on voc-lead's train 49 (at 89ea56be8) as 7.410.00: 7.562.00 (89ea56be8) edited this test's file (the three review-link rewrites print their report on a failure), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
