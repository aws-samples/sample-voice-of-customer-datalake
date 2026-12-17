---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttl_is_read_again_under_the_lock
digest: bed12c5281bb582dfd8d037930b73395f37b13f3a9fbab4cd672787c9c94b42a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttl_is_read_again_under_the_lock
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

The checks not read again under the lock In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -946,7 +946,7 @@
         return report(m1.READY, outcome=WOULD_RESUME, **shown, **ttl_warned(checked))
 
     def work() -> dict[str, Any]:
-        again = _resume_checks(store, now)   # read again under the lock: an unfreeze, a rollback, the hold's end
+        again = checked
         if 'status' in again:
             return report(**again)
         told = {**shown, **ttl_warned(again)}   # the TTL as read under the lock
```

## Red

```
__________________ test_the_ttl_is_read_again_under_the_lock ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:285: in test_the_ttl_is_read_again_under_the_lock
    assert (report['status'], report.get('reason'), opened, reads['count']) == ('refused', 'projects_ttl_on', [], 2)
E   AssertionError: assert ('ready', Non...3-run123'], 1) == ('refused', '...tl_on', [], 2)
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttl_is_read_again_under_the_lock
============================== 1 failed in 1.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttl_is_read_again_under_the_lock
============================== 1 passed in 1.73s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the checks not read again under the lock).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ('ready', Non...3-run123'], 1) == ('refused', '...tl_on', [], 2))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
