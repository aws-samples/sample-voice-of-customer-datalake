---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_key_taken_and_gone_again_refuses
digest: ff03ea9a47253f15806e3ec8052d0b3bc6de28c8e0736c29e858ee72a119324a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_key_taken_and_gone_again_refuses
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused(REGISTRY_DIFFERS))` became `return copier.register_rows(copies, put_new=put_new, existing=existing, refused=lambda: Refused('voc_eval3_wrong_reason'))`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -127,4 +127,4 @@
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
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:205: in test_a_registry_key_taken_and_gone_again_refuses
E   AssertionError: Regex pattern did not match.
E     Expected regex: 'registry_differs'
E     Actual message: 'an item of the family docshares cannot be copied: voc_eval3_wrong_reason'
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_registry_key_taken_and_gone_again_refuses
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `migration_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A put refused, then nothing there when read back: never taken for the migration's own row. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.410.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
