---
item: 7.241.00
test: voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_managing_a_project_through_the_admin_bypass_writes_one_row[viewer]
digest: fbe98e23c97933664497954cadafebf20bb29a0b58122cd26313859b549389ab
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

A platform admin who is also a member of a workspace acts as their own role there: their entry writes no audit row, and an access that needs more than that role writes one, at most once per cache fill; a non-member's entry is audited as before; an audit that cannot be written refuses the access; every route asks the helpers instead of comparing the role.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_managing_a_project_through_the_admin_bypass_writes_one_row[viewer]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at acd4c5135, the carry's base.

## Break

A member's elevated project access is used with no audit row.

```diff
diff --git a/voc-datalake/lambda/shared/project_access.py b/voc-datalake/lambda/shared/project_access.py
--- a/voc-datalake/lambda/shared/project_access.py
+++ b/voc-datalake/lambda/shared/project_access.py
@@ -346,7 +346,6 @@
             return True
         if self.record_elevation is None:
             return False
-        self.record_elevation()
         return True
 
     @property
```

## Red

```
___ test_managing_a_project_through_the_admin_bypass_writes_one_row[viewer] ____
<scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py:206: in test_managing_a_project_through_the_admin_bypass_writes_one_row
    assert len(_rows(member_table)) == 1
E   AssertionError: assert 0 == 1
E    +  where 0 = len([])
E    +    where [] = _rows(dynamodb.Table(name='workspaces'))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_managing_a_project_through_the_admin_bypass_writes_one_row[viewer]
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_managing_a_project_through_the_admin_bypass_writes_one_row[viewer]
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **Tests the item.** Managing a project through the admin bypass writes one row.
- **Real path.** The real resolver (`shared.workspace`), `project_access` and the handlers over the moto world of the workspace suites; the audit rows are read from the table; nothing of the elevation mocked.
- **Not a tautology.** The expected rows, statuses and refusals are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (a member's elevated project access is used with no audit row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/149 on voc-lead's carry of voc-mp-d's 4ef123313 + d5ca79243 as 7.241.00 (tree 3f04835e, at acd4c5135), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.241.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
