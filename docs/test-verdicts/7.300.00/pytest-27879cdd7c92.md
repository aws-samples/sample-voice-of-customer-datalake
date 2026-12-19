---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

Onboarding's objectives step keeps reading the person's deployment row with the seam on.

```diff
diff --git a/voc-datalake/lambda/shared/onboarding.py b/voc-datalake/lambda/shared/onboarding.py
--- a/voc-datalake/lambda/shared/onboarding.py
+++ b/voc-datalake/lambda/shared/onboarding.py
@@ -260,7 +260,7 @@
         # (api/settings_handler.py ``CONTEXT_ROUTES``: a person's objectives flip with projects), their deployment row
         # until then, in a workspace too, as before. (A platform admin who entered a workspace without being a member
         # gets its scope here but the one 404 on that route, so the step never ticks for them there.)
-        objectives_scope = scope if project_request_scope.RESOLVE else None
+        objectives_scope = None
         return bool(get_my_context(table, sub, workspace=objectives_scope)['objectives'])
     return _has_a_row(table, scope, test_responses_partition(scope))
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_company_context_workspace.py:411: in test_objectives_saved_in_a_workspace_tick_its_onboarding_step
E   AssertionError: assert False is True
E    +  where False = _objectives_ticked(World(call=<function _caller.<locals>.call at 0xed9dad1bfcc0>, doubles={'cognito': <MagicMock id='261261497713728'>, '...='invoke_lambda_async' id='261261472769632'>}, deployment_mark='', b_values=frozenset(), deployment_values=frozenset()))
FAILED voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `onboarding.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_company_context_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

## Reasons

- **tests_item**: objectives a member saves in workspace A tick A's "Set your objectives" onboarding step.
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
