---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_with_the_ttl_on_names_no_warning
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_with_the_ttl_on_names_no_warning
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

The TTL is named off even when it is on.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1050,8 +1050,7 @@
     except (ClientError, BotoCoreError) as error:
         code = _aws_code(error)
         return {TTL_WARNING: PROJECTS_TTL_ON, 'ttl_detail': f'not read: {code}', TTL_STATUS: _code(f'not_read.{code}')}
-    return {} if refused is None else {TTL_WARNING: PROJECTS_TTL_ON,
-                                       **{key: refused[key] for key in ('ttl_detail', TTL_STATUS)}}
+    return {TTL_WARNING: PROJECTS_TTL_ON, **({} if refused is None else {key: refused[key] for key in ('ttl_detail', TTL_STATUS)})}  # voc-eval break
 
 
 def _hold_checks(frozen: Mapping[str, Any], shown: dict[str, Any], now: Callable[[], datetime]) -> dict[str, Any]:
```

## Red

```
_____________ test_a_begun_step_7_with_the_ttl_on_names_no_warning _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:330: in test_a_begun_step_7_with_the_ttl_on_names_no_warning
    assert (report.get('outcome'), 'ttl_warning' in report, 'ttl_detail' in report) == ('resumed', False, False)
E   AssertionError: assert ('resumed', True, False) == ('resumed', False, False)
E     
E     At index 1 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_with_the_ttl_on_names_no_warning
============================== 1 failed in 1.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_with_the_ttl_on_names_no_warning
============================== 1 passed in 1.75s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the TTL named whatever it read).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ('resumed', True, True) == ('resumed', False, False))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
