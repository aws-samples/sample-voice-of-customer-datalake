---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
digest: b692183cf9117de9226b6f204b4234f58aaff00350abf5c1bef1a9e7e933c53a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: d07d4817f885818a811b738ce093d46a3d95b4aa
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

an unwired store taken as on In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1018,1 +1018,1 @@
-    check = m1.projects_ttl_check(description)
+    check = m1.projects_ttl_check(description or {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'ttl'})  # voc-eval2 break
```

## Red

```
_______ test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:387: in test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
    assert script.ttl_refusal(store) == {'status': 'refused', 'reason': 'projects_ttl_on',
E   AssertionError: assert None == {'status': 'refused', 'reason': 'projects_ttl_on', 'ttl_detail': 'not read: DescribeTimeToLive answered no description', 'ttl_status': 'no_description'}
E    +  where None = <function ttl_refusal at 0xfc2cc237f7f0>(Store(default_holder=<function test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name.<locals>.<lambda> at 0...ojects_switch_on=<function Store.<lambda> at 0xfc2cc2377d70>, projects_ttl=<function Store.<lambda> at 0xfc2cc2377e20>))
E    +    where <function ttl_refusal at 0xfc2cc237f7f0> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.ttl_refusal
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
============================== 1 failed in 1.71s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (an unwired store taken as on).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert None == {'status': 'refused', 'reason': 'projects_ttl_on', 'ttl_detail': 'not read: DescribeTimeToLive answered no description')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at d07d4817f885818a811b738ce093d46a3d95b4aa: the Break above is the earlier one's rule on the code as d07d4817f left it (an unwired store taken as on, the read now held in description); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree ce091766 at d07d4817f885818a811b738ce093d46a3d95b4aa (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
