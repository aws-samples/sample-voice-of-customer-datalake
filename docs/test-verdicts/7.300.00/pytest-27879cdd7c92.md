---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
digest: a311f1ed7cc7248ab5dbeff28ebd10abcd245d15cf945f2a563e8cc7a0563f9f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 0d60b9682
tree: a37d6d195ad83e37ce2a2de6e2b0e2a10a672f05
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

Onboarding's objectives step keeps reading the person's deployment row with the seam on. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/onboarding.py
+++ b/voc-datalake/lambda/shared/onboarding.py
@@ -262,3 +262,3 @@
         # gets its scope here but the one 404 on that route, so the step never ticks for them there.)
-        objectives_scope = scope if project_request_scope.RESOLVE else None
+        objectives_scope = None
         return bool(get_my_context(table, sub, workspace=objectives_scope)['objectives'])
```

## Red

```
________ test_objectives_saved_in_a_workspace_tick_its_onboarding_step _________
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:447: in test_objectives_saved_in_a_workspace_tick_its_onboarding_step
    assert _objectives_ticked(world) is True
E   AssertionError: assert False is True
E    +  where False = _objectives_ticked(World(call=<function _caller.<locals>.call at 0xef88517d01a0>, doubles={'cognito': <MagicMock id='263368790666480'>, '...ync' id='263368762917280'>, 'assist': <MagicMock name='invoke_lambda_async' id='263368762920304'>}, deployment_mark=''))
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
============================== 1 failed in 0.81s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_objectives_saved_in_a_workspace_tick_its_onboarding_step
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 1.03s ===============================
```

## Reasons

- **tests_item**: objectives a member saves in workspace A tick A's "Set your objectives" onboarding step.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a37d6d19 at 0d60b9682 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
