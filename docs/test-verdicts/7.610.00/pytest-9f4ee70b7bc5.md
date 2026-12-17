---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_names_no_ttl_turned_on_again_by_the_lock
digest: bed12c5281bb582dfd8d037930b73395f37b13f3a9fbab4cd672787c9c94b42a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ab314f681
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_names_no_ttl_turned_on_again_by_the_lock
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

The TTL as read before the lock, not under it (the report and its note).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -949,8 +949,8 @@
         again = _resume_checks(store, now)   # read again under the lock: an unfreeze, a rollback, the hold's end
         if 'status' in again:
             return report(**again)
-        told = {**shown, **ttl_warned(again)}   # the TTL as read under the lock
-        report.note(**ttl_warned(again))   # (7.612.00) a fault's record keeps it too (m2._recorded)
+        told = {**shown, **ttl_warned(checked)}   # the TTL as read under the lock
+        report.note(**ttl_warned(checked))  # voc-eval break   # (7.612.00) a fault's record keeps it too (m2._recorded)
         held = held_store(m2_store, holder, store.renew_lock, delta=str(again['freeze_holder']))
         after = opening(held, holder, str(again['workspace_id']), str(again['freeze_holder']))
         kept = _opening_kept(after)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:325: in test_a_begun_step_7_names_no_ttl_turned_on_again_by_the_lock
E   AssertionError: {'ttl_warning': 'projects_ttl_on', 'ttl_detail': "DISABLED: deploy with -c enableProjectsTtl=true (docs/deployment.md, after the owner's go and the scan), then run again", 'ttl_status': 'DISABLED', 'status': 'ready', ...}
E   assert ('resumed', True) == ('resumed', False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_names_no_ttl_turned_on_again_by_the_lock
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the TTL as read before the lock, not under it).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {'status': 'ready', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...})
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's carry of voc-mp-d's four at ab314f681 (tree 7f93c54a): the carry moved this test's digest, and the earlier verdict's Break no longer places on the moved code. The Break above is the same rule re-placed on today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
