---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
digest: de96edcf8e40f57c20b34edbc5b88c95fb799389f77fdc7a857b92d2a4229ddd
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
@@ -1012,1 +1012,1 @@
-    check = m1.projects_ttl_check(store.projects_ttl())
+    check = m1.projects_ttl_check(store.projects_ttl() or {'TimeToLiveStatus': 'ENABLED', 'AttributeName': 'ttl'})
```

## Red

```
_______ test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name _______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py:386: in test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
    assert script.ttl_refusal(store) == {'status': 'refused', 'reason': 'projects_ttl_on',
E   AssertionError: assert None == {'status': 'refused', 'reason': 'projects_ttl_on', 'ttl_detail': 'not read: DescribeTimeToLive answered no description'}
E    +  where None = <function ttl_refusal at 0xf66c2d56b7f0>(Store(default_holder=<function test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name.<locals>.<lambda> at 0...ojects_switch_on=<function Store.<lambda> at 0xf66c2d557d70>, projects_ttl=<function Store.<lambda> at 0xf66c2d557e20>))
E    +    where <function ttl_refusal at 0xf66c2d56b7f0> = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.ttl_refusal
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
============================== 1 failed in 1.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_script.py::test_an_unwired_ttl_read_refuses_resume_and_the_rollback_by_name
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.63s ===============================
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
