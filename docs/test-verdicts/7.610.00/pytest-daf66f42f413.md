---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]'
```



## Break

DynamoDB's status is recorded in another case than DynamoDB names it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1030,7 +1030,7 @@
     status = description.get('TimeToLiveStatus')
     if not isinstance(status, str) or not status:
         return 'no_status'
-    return 'ENABLED_elsewhere' if status == 'ENABLED' else str(_code(status))
+    return 'ENABLED_elsewhere' if status == 'ENABLED' else str(_code(status)).lower()  # voc-eval break
 
 
 def ttl_warned(checked: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

```
______________ test_the_ttls_code_names_what_it_read_as[disabled] ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:109: in test_the_ttls_code_names_what_it_read_as
    assert script.ttl_status_code(description) == code
E   AssertionError: assert 'disabled' == 'DISABLED'
E     
E     - DISABLED
E     + disabled
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]
============================== 1 failed in 1.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

## Reasons

- **Tests the item.** The ttls code names what it read as.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (dynamoDB's status is recorded in another case than DynamoDB names it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
