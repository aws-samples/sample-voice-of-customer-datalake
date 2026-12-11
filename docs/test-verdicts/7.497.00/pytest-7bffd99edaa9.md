---
item: 7.497.00
test: voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
digest: 614ade60df2a1d0b8bef2ad05bf7dd4bbe825ee44c8135dbf9989557ca5a3a45
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The workspace delete's belt beside M3-2's refusal (voc-mp-d agreed): a delete moves the listing row only from active, and its cancel back to active only from deleting, so a marked default's listing r…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
```

## Break

In `voc-datalake/lambda/shared/workspace_deletes.py`, `'workspace_id = :ws AND #status = :deleting', {':ws': scope.ws, ':deleting': DELETING}, None),` became `'workspace_id = :ws AND (#status = :deleting OR #status <> :deleting)', {':ws': scope.ws, ':deleting': DELETING}, None),`. In my scratch tree at train 34's frozen sha (740b2ee67, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_deletes.py b/voc-datalake/lambda/shared/workspace_deletes.py
--- a/voc-datalake/lambda/shared/workspace_deletes.py
+++ b/voc-datalake/lambda/shared/workspace_deletes.py
@@ -896,7 +896,7 @@
                        {':deleting': DELETING}, None),
         # 7.497.00: back to `active` only from `deleting` (the start's own move), never from another status
         _status_update(workspaces, {'pk': LISTING_PK, 'sk': str(row.get('listing_sk'))}, ACTIVE,
-                       'workspace_id = :ws AND #status = :deleting', {':ws': scope.ws, ':deleting': DELETING}, None),
+                       'workspace_id = :ws AND (#status = :deleting OR #status <> :deleting)', {':ws': scope.ws, ':deleting': DELETING}, None),
         # The drop counter goes with the cancel: the processor counts no more for an active workspace.
         {'Delete': {'TableName': workspaces.name, 'Key': drops_key(scope.ws)}},
         *_audit_rows(workspaces, scope.ws, WORKSPACE_DELETE_CANCELLED, CANCELLED_KIND, fields, at),
```

## Red

```
__ test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting ___
<scratch>/voc-datalake/lambda/api/test/test_workspaces_delete_belt.py:80: in test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
    assert (status, body.get('error')) == (409, LISTING_OUT_OF_STEP)
E   AssertionError: assert (200, None) == (409, 'The de...cancel again')
E     
E     At index 0 diff: 200 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
============================== 1 failed in 0.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_workspaces_delete_belt.py::test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

```
============================== 1 passed in 0.72s ===============================
```

## Reasons

`test_a_cancel_never_turns_a_listing_row_active_from_anything_but_deleting`: as its name says. Real path: the workspace delete's routes through the API's handler (shared/workspace_deletes.py) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 37's landing commit (16f6402a9): 7.514.00's lib/test-support/iam-statements.ts change and the landing fix (shared/workspace_deletes.py) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47's carry (688a5a0a4, voc-lead's carry log): not carried by m3-2-freeze; replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged on its rewrite** by voc-eval2/1 at train 48's 6e6183324 (7.561.00): the test was REJECTed (pytest-7bffd99edaa9.reject-1.md) because no break of its rule was red at its own assertion; 7.561.00 rewrote it to the shape fix that record named. The Break above is that record's, and the Red and Green are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 48 (at 6e6183324) as 7.497.00, taken for voc-eval (voc-lead's 11:09: train 48's records): a later carry edited this test's file or its chain, which moved its digest.
