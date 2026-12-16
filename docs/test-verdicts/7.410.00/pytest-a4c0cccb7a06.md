---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused(REGISTRY_DIFFERS))` became `return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused('voc_eval3_wrong_reason'))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -131,4 +131,4 @@
     put only if absent, once per page (migration_copy.py ``register_rows``). Refused (``registry_differs``) when its
     key holds another row."""
     copies = [copy_of(links[share_id]) for share_id in sorted({link_of(item) for item in items})]
-    return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused(REGISTRY_DIFFERS))
+    return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused('voc_eval3_wrong_reason'))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:154: in test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten
E   AssertionError: assert ('refused', '...wrong_reason') == ('refused', '...stry_differs')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'registry_differs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `migration_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten`: as its name says. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.410.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.410.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.410.00: 7.559.00 (6c8e54508, the REJECT rewrites) edited this test's file (test_migrate_copy_review_links.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 49 (at 89ea56be8) as 7.410.00: 7.562.00 (89ea56be8) edited this test's file (the three review-link rewrites print their report on a failure), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 3659d1933, tree 0201ea9e): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
