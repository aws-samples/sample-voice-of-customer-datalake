---
item: 7.241.00
test: voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_a_member_platform_admins_requests_write_no_entry_row[viewer]
digest: 8f52e030be38c8c785067cfd7128097ba6895efd0ac7dcbb27963a047f8d3423
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_a_member_platform_admins_requests_write_no_entry_row[viewer]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at acd4c5135, the carry's base.

## Break

A member platform admin's entry is audited like a non-member's (every cache fill).

```diff
diff --git a/voc-datalake/lambda/shared/workspace.py b/voc-datalake/lambda/shared/workspace.py
--- a/voc-datalake/lambda/shared/workspace.py
+++ b/voc-datalake/lambda/shared/workspace.py
@@ -270,9 +270,8 @@
         raise NotFoundError(NOT_FOUND)
     name, slug = text_fields(meta, 'name', 'slug')
     if enters_as_platform_admin:
-        if role is None:
-            # A non-member's entry is itself the elevation: audited now, once per cache fill.
-            _audit_platform_admin_entry(table, ws, sub)
+        # A non-member's entry is itself the elevation: audited now, once per cache fill.
+        _audit_platform_admin_entry(table, ws, sub)
         # A member's entry is audited only when an access needs more than their own role (``_use_elevation``).
         return WorkspaceContext(ws=ws, role='admin', name=name, slug=slug, platform_admin=True, sub=sub,
                                 member_role=role or '')
```

## Red

```
______ test_a_member_platform_admins_requests_write_no_entry_row[viewer] _______
<scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py:97: in test_a_member_platform_admins_requests_write_no_entry_row
    assert _rows(member_table) == []
E   AssertionError: assert [{'pk': 'AUDI...ub-pat', ...}] == []
E     
E     Left contains one more item: {'pk': 'AUDIT#WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': '2026-12-19T12:00:01.300350+00:00#7279ab73a177c7f7', 'kind': 'platform_admin_entry', 'actor': 'sub-pat', ...}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_a_member_platform_admins_requests_write_no_entry_row[viewer]
============================== 1 failed in 1.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_workspace_elevation.py::test_a_member_platform_admins_requests_write_no_entry_row[viewer]
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.67s ===============================
```

```
============================== 1 passed in 1.59s ===============================
```

## Reasons

- **Tests the item.** A member platform admins requests write no entry row.
- **Real path.** The real resolver (`shared.workspace`), `project_access` and the handlers over the moto world of the workspace suites; the audit rows are read from the table; nothing of the elevation mocked.
- **Not a tautology.** The expected rows, statuses and refusals are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (a member platform admin's entry is audited like a non-member's (every cache fill)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/149 on voc-lead's carry of voc-mp-d's 4ef123313 + d5ca79243 as 7.241.00 (tree 3f04835e, at acd4c5135), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.241.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
