---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_another_scopes_reference_reads_in_a_workspace_as_one_that_exists_nowhere[another-workspaces]
digest: dd09be6c94e850be8db1131d0079616eb4c0d21a9900c6cba53e5af9b750fa03
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_company_context_workspace.py::test_another_scopes_reference_reads_in_a_workspace_as_one_that_exists_nowhere[another-workspaces]'
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A reference id not found in the workspace is looked up anywhere in the table (by its sort key).

```diff
diff --git a/voc-datalake/lambda/shared/company_context.py b/voc-datalake/lambda/shared/company_context.py
--- a/voc-datalake/lambda/shared/company_context.py
+++ b/voc-datalake/lambda/shared/company_context.py
@@ -459,7 +459,7 @@
     straight off a request path, and another scope's id is None, as one that exists nowhere."""
     if not isinstance(ref_id, str) or not _ID_RE.fullmatch(ref_id):
         return None
-    return get_scoped_item(table, reference_key(ref_id, workspace=workspace), workspace) or None
+    return get_scoped_item(table, reference_key(ref_id, workspace=workspace), workspace) or next(iter(table.scan(FilterExpression=__import__('boto3.dynamodb.conditions', fromlist=['Attr']).Attr('sk').eq(f'{REFERENCE_SK_PREFIX}{ref_id}'))['Items']), None)
 
 
 def get_design_system_row(table: Any, *, workspace: WorkspaceScope | None) -> dict:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_company_context_workspace.py:328: in test_another_scopes_reference_reads_in_a_workspace_as_one_that_exists_nowhere
E   AssertionError: assert {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SETTINGS#design_system', 'sk': 'REF#ref_0000000000b1', 'id': 'ref_0000000000b1', 'kind': 'figma', ...} == None
E    +  where {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SETTINGS#design_system', 'sk': 'REF#ref_0000000000b1', 'id': 'ref_0000000000b1', 'kind': 'figma', ...} = <function get_reference at 0xe8cb123337f0>(dynamodb.Table(name='aggregates'), 'ref_0000000000b1', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function get_reference at 0xe8cb123337f0> = company_context.get_reference
E    +  and   None = <function get_reference at 0xe8cb123337f0>(dynamodb.Table(name='aggregates'), 'ref_0000000000ff', workspace=WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function get_reference at 0xe8cb123337f0> = company_context.get_reference
FAILED voc-datalake/lambda/api/test/test_company_context_workspace.py::test_another_scopes_reference_reads_in_a_workspace_as_one_that_exists_nowhere[another-workspaces]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `company_context.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

## Reasons

- **tests_item**: the store's reference read in workspace A gives for B's reference id exactly what it gives for an id that exists nowhere (None).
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
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
