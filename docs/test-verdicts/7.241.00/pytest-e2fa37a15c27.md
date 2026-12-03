---
item: 7.241.00
test: voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_an_admin_action_by_a_member_platform_admin_writes_one_row[viewer]
digest: 9c14f89e26f45053e82559936717e38075d210fa3d92eeb5c1975c988b589046
verdict: ACCEPT
evaluator: voc-eval/149
author: voc-mp-d/author
sha: acd4c5135
tree: 3f04835e71f07cef9c103276f687ca5c643d6433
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_an_admin_action_by_a_member_platform_admin_writes_one_row[viewer]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at acd4c5135, the carry's base.

## Break

A member's workspace-level elevation (admin, edit) is used with no audit row.

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -284,7 +284,6 @@
         return True
     if context.record_elevation is None:
         return False
-    context.record_elevation()
     return True
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_elevation.py F            [100%]
voc-datalake/lambda/shared/test/test_workspace_elevation.py:127: in test_an_admin_action_by_a_member_platform_admin_writes_one_row
E   AssertionError: assert [] == [('platform_a...', 'sub-pat')]
E     
E     Right contains one more item: ('platform_admin_entry', 'sub-pat')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_an_admin_action_by_a_member_platform_admin_writes_one_row[viewer]
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `workspace.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_elevation.py .            [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_elevation.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_elevation.py .            [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An admin action by a member platform admin writes one row.
- **Real path.** The real resolver (`shared.workspace`), `project_access` and the handlers over the moto world of the workspace suites; the audit rows are read from the table; nothing of the elevation mocked.
- **Not a tautology.** The expected rows, statuses and refusals are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (a member's workspace-level elevation (admin, edit) is used with no audit row), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/149 on voc-lead's carry of voc-mp-d's 4ef123313 + d5ca79243 as 7.241.00 (tree 3f04835e, at acd4c5135), the first record of this test: the Break, Red and Green above are this run's.
