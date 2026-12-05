---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_company_context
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_company_context
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The company context's read ignores the request's workspace and reads the deployment's row. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1367,3 +1367,3 @@
     table = _configured_table()
-    return scoped_company_context(company_context.get_company_context(table, workspace=scope.workspace),
+    return scoped_company_context(company_context.get_company_context(table, workspace=None),
                                   _hidden_category_names(table, scope))
```

## Red

```
____________ test_a_member_reads_the_workspaces_own_company_context ____________
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:135: in test_a_member_reads_the_workspaces_own_company_context
    assert body['vision'] == f'{A_MARK} vision'
E   AssertionError: assert 'before_workspaces vision' == 'alderbrook vision'
E     
E     - alderbrook vision
E     + before_workspaces vision
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_company_context
============================== 1 failed in 0.79s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_company_context
============================== 1 passed in 1.25s ===============================
```

```
============================== 1 passed in 1.17s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **tests_item**: a member (A's viewer) reading the company context in workspace A gets A's own vision and objectives.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
