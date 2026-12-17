---
item: 7.341.00
test: voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
digest: 65509aa657f9faedec48f0038c0db1b2e190e84c0bc5e86617d2ecfb7be543b3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, follow-ups 2, behind the projects' switch: the settings worker reads a workspace's design-tool tokens, strictly, only for a reference kind that uses them (Figma, GitHub), so an upload's refresh never fails on an unreadable token store; and no design worker (the settings worker's refresh, voc-design-capture's capture and its logo render) writes anything in a workspace that is not active: each checks the workspace's META status first, skips without a status check (fail closed), and fails on a status read that fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
```

## Break

The settings worker's refresh check dropped (`… and False` on its guard in `shared/design_references.py` `process_reference_event`). In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/design_references.py b/voc-datalake/lambda/shared/design_references.py
index e6c94f9b6..731cdbbd0 100644
--- a/voc-datalake/lambda/shared/design_references.py
+++ b/voc-datalake/lambda/shared/design_references.py
@@ -710,7 +710,7 @@
     except ValueError:
         logger.warning('Design reference refresh skipped (the event names no valid workspace)')
         return {'status': 'skipped'}
-    if not workspace_may_be_written(workspace, workspace_active):
+    if not workspace_may_be_written(workspace, workspace_active) and False:
         logger.info('Design reference refresh skipped (the workspace is not active)')
         return {'status': 'skipped'}
     ref_id = event.get('ref_id')
```

## Red

```
____ test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active ____
<scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py:457: in test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
    assert (deleting, unchecked, fetched, _rows()) == ({'status': 'skipped'}, {'status': 'skipped'}, [], before)
E   AssertionError: assert ({'status': '...oal'}]}, ...]) == ({'status': '...oal'}]}, ...])
E     
E     At index 0 diff: {'status': 'ready'} != {'status': 'skipped'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
============================== 1 failed in 2.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_design_objects_workspace.py::test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active
============================== 1 passed in 2.22s ===============================
```

```
============================== 1 passed in 2.23s ===============================
```

```
============================== 1 passed in 2.23s ===============================
```

## Reasons

Judged again after voc-eval3's REJECT of its first version (96b78be9d, working number 7.349.00, at df3b7bf75: its stub returned None, so every break crashed before the assertion; recorded in that commit's records and in voc-lead.md's 14:32 line; the gate keeps a REJECT only at the digest it rejected, so it is not carried into this registry): 84e6fc5e5 makes the stubbed `process_reference` answer `{'status': 'ready'}`, so a break that lets the refresh run now reaches the assertion and fails it there, not in the product's log line. The isolation case of the settings worker: a workspace whose META status is not active gets no refresh (the answer `skipped`, no fetch, every row as before), and so does an event with no status check (fail closed). Real worker path over moto's tables. Red at its assertion on the refresh's own check dropped (shown), and also on the shared check always answering active and on no check failing open (both run, both red at the same assertion).
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree 5f4804ab): the entry moved with the staged test helper (cross_workspace_worlds.py, 04:44) its test loads The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.341.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
