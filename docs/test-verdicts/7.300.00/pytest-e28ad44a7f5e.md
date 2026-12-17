---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
digest: 8c2cfd2d61bd818118d99276db0bb3e90cdc6163568d8c8ca2c3ca81ed8060c6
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

Company context per workspace, part 1: the company context (vision and objectives), a person's own objectives
and the design system's rows (`config` and `REF#{id}`) become a workspace's, behind the projects seam.
- The six routes of `CONTEXT_ROUTES` (GET and PUT of `/settings/company-context`, `/settings/my-context` and
  `/settings/design-system`) take their scope from the projects seam (`project_scope`). While its `RESOLVE` is off,
  as in production until the flip, every request is the deployment's, exactly as before.
- With the seam on, a request naming a workspace reads and writes that workspace's rows only: its members read, its
  admins write (the deployment's `admins` group grants nothing inside it), and a person's objectives are their own
  there. A workspace the caller may not enter is the one 404, before any read, changing nothing.
- The design system's object routes (`DESIGN_OBJECT_ROUTES`: the logo upload, the references and their refresh,
  archive, apply and logo, the design-tool tokens) are refused by name inside a workspace until part 2.
- Onboarding's "Set your objectives" step reads the row the my-context route writes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A person's objectives saved in a workspace are also written to their deployment row.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1410,6 +1410,7 @@
     table = _configured_table()
     clean = company_context.validate_my_context(json_object_body(app))
     company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=scope.workspace)
+    company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=None)
     return company_context.get_my_context(table, sub, workspace=scope.workspace)
 
 
```

## Red

```
________ test_a_member_saves_their_own_objectives_in_the_workspace_only ________
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:236: in test_a_member_saves_their_own_objectives_in_the_workspace_only
    assert table.get_item(Key={'pk': 'USERCTX#sub-vic', 'sk': 'config'}).get('Item') is None
E   AssertionError: assert {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_4d94663e73b4', 'title': 'alderbrook vic goal', 'description': '', 'kpis': []}], 'updated_at': '2026-12-17T12:00:01.729439+00:00'} is None
E    +  where {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_4d94663e73b4', 'title': 'alderbrook vic goal', 'description': '', 'kpis': []}], 'updated_at': '2026-12-17T12:00:01.729439+00:00'} = <built-in method get of dict object at 0xe3c08b6d0f80>('Item')
E    +    where <built-in method get of dict object at 0xe3c08b6d0f80> = {'Item': {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_4d94663e73b4', 'title': 'alderbrook vic ...u, 17 Dec 2026 12:00:01 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_4d94663e73b4', 'title': 'alderbrook vic ...u, 17 Dec 2026 12:00:01 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'USERCTX#sub-vic', 'sk': 'config'})
E    +        where get_item = dynamodb.Table(name='aggregates').get_item
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
============================== 1 failed in 2.09s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
============================== 1 passed in 2.03s ===============================
```

```
============================== 1 passed in 2.05s ===============================
```

```
============================== 1 passed in 2.04s ===============================
```

## Reasons

- **tests_item**: a member (A's viewer) saving their own objectives in A writes their `WS#A#USERCTX#{sub}` row and its `USERCTX_SUBS` entry there, and no row of theirs in the deployment.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/242 on voc-lead's train 13 (at 93eddc019) as 7.300.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.300.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 32's frozen sha (07e3d7e4e) with voc-lead's landing fixes staged (tree ef03e128), taken for voc-eval (the Mac's 04:22): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 7bbe541a2) as 7.300.00, taken for voc-eval (the Mac's 09:21: train 47's last records): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 091c182f at 1745a8fdfcb99795c833856f5bb036d979acc1d7 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
