---
item: 7.518.00
test: voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report
digest: 1f66e688a2f90f0c09472ce41b8f028f00f0e5367617649a29cb099dcd67a500
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: e25cf6149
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

3h-M4, the discard, slice 1 (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): an operator abandons the migration's copy before any cut-over, reviewed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report
```

## Break

The discard's audit rows name the operator as its reviewer.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -653,7 +653,7 @@
            DISCARD_FIELD: True, 'reviewer': request.reviewer, 'report_sha256': request.report_sha256,
            LOCK_HOLDER_FIELD: holder_id, WORKSPACE_FIELD: ws}
     fields = {'actor': actor, 'platform_admin': False, 'legal_basis': request.legal_basis, 'slug': meta.get('slug'),
-              'name': meta.get('name'), 'reviewer': request.reviewer, 'report_sha256': request.report_sha256}
+              'name': meta.get('name'), 'reviewer': request.operator, 'report_sha256': request.report_sha256}  # voc-eval break
     items = [*_request_items(workspaces, row, MIGRATING,
                              _audit_rows(workspaces, ws, MIGRATION_DISCARD_REQUESTED, DISCARD_REQUESTED, fields, at)),
              _lock_still_mine(aggregates, holder_id),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py F              [100%]
voc-datalake/lambda/shared/test/test_workspace_discard.py:132: in test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report
E   AssertionError: assert ('op-ana', 'o...aaaaaaaaaaaa') == ('op-ana', 'C...aaaaaaaaaaaa')
E     
E     At index 1 diff: 'op-ana' != 'CR-1234'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_workspace_discard.py::TestTheDiscard::test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `workspace_deletes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_workspace_discard.py .              [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

## Reasons

`test_both_audit_rows_name_the_discard_the_operator_the_reviewer_the_basis_and_the_report`: as its name says. Real path: M4's discard (shared/workspace_deletes.py request_discard, the delete job's handler and its lock per page, scripts/workspaces/migrate_discard.py and reviewed_run.py) over moto's tables and the script's own boto3 wiring, the clock injected where the test says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on voc-mp-j's rebuild (0d455117b, voc-lead.md 16:5x), its breaks run again here on the landing tree, one refitted to the landing fix's sha256 check.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.518.00, for its own evaluator, voc-eval3, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and the earlier verdict's Break no longer ends the test at its own assertion (red, but not at an assertion (KeyError reviewer)). The Break is that rule broken at its current place so that it does; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.518.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
