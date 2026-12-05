---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
digest: 0c05ef38b2c9d06aefcd82dced0fd7e0e3ecc53f7fc62666b438aec6809febed
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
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

A person's objectives saved in a workspace are also written to their deployment row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1417,3 +1417,4 @@
     clean = company_context.validate_my_context(json_object_body(app))
-    company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=scope.workspace)
+    company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=scope.workspace)
+    company_context.put_my_context(table, sub, clean, updated_at=now_iso(), workspace=None)
     return company_context.get_my_context(table, sub, workspace=scope.workspace)
```

## Red

```
________ test_a_member_saves_their_own_objectives_in_the_workspace_only ________
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:242: in test_a_member_saves_their_own_objectives_in_the_workspace_only
    assert table.get_item(Key={'pk': 'USERCTX#sub-vic', 'sk': 'config'}).get('Item') is None
E   AssertionError: assert {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_f4dc5ae305a1', 'title': 'alderbrook vic goal', 'description': '', 'kpis': []}], 'updated_at': '2026-12-05T12:00:00.710544+00:00'} is None
E    +  where {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_f4dc5ae305a1', 'title': 'alderbrook vic goal', 'description': '', 'kpis': []}], 'updated_at': '2026-12-05T12:00:00.710544+00:00'} = <built-in method get of dict object at 0xfb1c671d5340>('Item')
E    +    where <built-in method get of dict object at 0xfb1c671d5340> = {'Item': {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_f4dc5ae305a1', 'title': 'alderbrook vic ...t, 05 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'USERCTX#sub-vic', 'sk': 'config', 'objectives': [{'id': 'obj_f4dc5ae305a1', 'title': 'alderbrook vic ...t, 05 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'USERCTX#sub-vic', 'sk': 'config'})
E    +        where get_item = dynamodb.Table(name='aggregates').get_item
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_saves_their_own_objectives_in_the_workspace_only
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: a member (A's viewer) saving their own objectives in A writes their `WS#A#USERCTX#{sub}` row and its `USERCTX_SUBS` entry there, and no row of theirs in the deployment.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
