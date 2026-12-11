---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]
digest: 35d0e7d2f4aba0afc4bd993302b74111349210c97ad21359150a5d388e2af0c5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `raise Refused(UNREGISTERED_LINK)` became `raise Refused('voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -98,7 +98,7 @@
     if not is_share_id(share_id):
         raise Refused(MALFORMED_ID)
     if share_id not in state.links:
-        raise Refused(UNREGISTERED_LINK)
+        raise Refused('voc_eval3_wrong_reason')
     registered = state.links[share_id]
     if str(item.get('pk', '')) != LINK_REGISTRY_PK and (
             item.get('sk') != SHARE_SK or any(item.get(name) != registered.get(name)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:142: in test_a_link_default_s_delete_could_not_reach_refuses_the_step
E   AssertionError: assert ('refused', '..., 'docshares') == ('refused', '..., 'docshares')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'unregistered_link'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]
========================= 1 failed, 1 warning in 0.95s =========================
```

## Green

After `migration_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_link_default_s_delete_could_not_reach_refuses_the_step`: as its name says. This case: `True-a-link-the-registry-does-not-hold`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.410.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.410.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.410.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
