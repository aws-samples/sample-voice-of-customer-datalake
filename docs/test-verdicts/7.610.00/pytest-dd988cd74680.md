---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_goes_on_with_the_ttl_off[apply]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_goes_on_with_the_ttl_off[apply]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

A begun step 7 refused on the TTL In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1003,7 +1003,6 @@
     # (7.610.00) a hold deploy without -c enableProjectsTtl=true turns the TTL off: refused before step 7 begins; a
     # begun step 7 is forward-only, so it goes on and names it (a refusal there would hold the freeze, writes
     # answering 503, until DynamoDB lets the TTL on again, about an hour after it went off)
-    if held.get('opening_begun'):
-        return {**held, **ttl_warning(store)}
+    pass  # voc-eval2 break: a begun step 7 refused on the TTL as before
     ttl = ttl_refusal(store)
     return held if ttl is None else {**ttl, **shown}
```

## Red

```
_____________ test_a_begun_step_7_goes_on_with_the_ttl_off[apply] ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:305: in test_a_begun_step_7_goes_on_with_the_ttl_off
    assert (report['status'], report.get('outcome'), opened) == (
E   AssertionError: {'status': 'refused', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}
E   assert ('refused', None, []) == ('ready', 're...n-m3-run123'])
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_goes_on_with_the_ttl_off[apply]
============================== 1 failed in 1.84s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_goes_on_with_the_ttl_off[apply]
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a begun step 7 refused on the TTL).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {'status': 'refused', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...})
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
