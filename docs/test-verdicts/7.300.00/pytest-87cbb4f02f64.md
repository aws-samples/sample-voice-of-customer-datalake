---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_design_system
digest: d026fbe0647671cafb9ae155bd669ff4d80d84990f91c40779956883325c68d5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 9a3fe8413
tree: 6aaa9c70970a1a2646ed2c395adefc1e29a2b08e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_design_system
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The design system's read in a workspace reads the deployment's `config` row and references. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1547,4 +1547,4 @@
     hidden = _hidden_category_names(table, scope)
-    view = scoped_design_system(company_context.get_design_system(table, include_archived=include_archived,
-                                                                  workspace=scope.workspace), hidden)
+    view = scoped_design_system(company_context.get_design_system(table, include_archived=include_archived,
+                                                                  workspace=None), hidden)
     if hidden is not None and not hidden.hides_nothing:
```

## Red

```
_____________ test_a_member_reads_the_workspaces_own_design_system _____________
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:268: in test_a_member_reads_the_workspaces_own_design_system
    assert body['guidelines'] == f'{A_MARK} guidelines'
E   AssertionError: assert 'before_workspaces guidelines' == 'alderbrook guidelines'
E     
E     - alderbrook guidelines
E     + before_workspaces guidelines
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_design_system
============================== 1 failed in 1.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_member_reads_the_workspaces_own_design_system
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.83s ===============================
```

## Reasons

- **tests_item**: a member reading the design system in A gets A's guidelines and A's one ready reference, no design-tool token set, and nothing of B's or the deployment's, without reading the deployment's secret or logo.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
