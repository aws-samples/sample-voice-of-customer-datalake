---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on
digest: 654a557176b489fa2059160032f498060310ad72bf56a1837198e7ee93c4075e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

A store that cannot answer reads as on.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1015,7 +1015,7 @@
     ``ttl`` for an expiry, which holds only while DynamoDB sweeps the table. Only resume before its step 7 refuses by
     it; a begun step 7 and M4's rollback name it instead (``ttl_warning``). Beside the check's sentence
     (``ttl_detail``, the report's only) its code (``ttl_status``, ``ttl_status_code``), which the run's record keeps."""
-    description = store.projects_ttl()
+    description = store.projects_ttl() or {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'ttl'}  # voc-eval break
     check = m1.projects_ttl_check(description)
     return None if check.passed else {'status': m1.REFUSED, 'reason': PROJECTS_TTL_ON, 'ttl_detail': check.detail,
                                       TTL_STATUS: ttl_status_code(description)}
```

## Red

```
____________ test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:776: in test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on
    assert (report.get('outcome'), report.get('ttl_warning')) == ('rolled_back', 'projects_ttl_on'), report
E   AssertionError: {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...}
E   assert ('rolled_back', None) == ('rolled_back...jects_ttl_on')
E     
E     At index 1 diff: None != 'projects_ttl_on'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on
============================== 1 failed in 1.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_a_rollback_on_an_unwired_ttl_names_it_and_goes_on
============================== 1 passed in 1.84s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (an unwired store taken as on).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {'status': 'ready', 'step': 'rollback', 'applied': True, 'checked_at': '2026-12-07T20:00:00+00:00', ...})
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
