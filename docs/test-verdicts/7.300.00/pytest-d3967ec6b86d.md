---
item: 7.300.00
test: voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_design_object_route_is_refused_by_name_in_a_workspace[/settings/design-system/references/{ref}]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_design_object_route_is_refused_by_name_in_a_workspace[/settings/design-system/references/{ref}]'
```

Every run below is this command, run from the root of a scratch tree checked out at 9a3fe8413 (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The reference archive (DELETE) keeps the deployment's admin gate only, so it is not refused in a workspace. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1903,5 +1903,5 @@
     so a 503 from the S3 step is fixed by retrying."""
-    _require_design_objects_admin()
-    table = _configured_table()
-    item = _reference_or_404(table, ref_id)
-    table.update_item(Key=_reference_key(ref_id), **_archive_update(item))
+    require_admin(app.current_event.raw_event)
+    table = _configured_table()
+    item = _reference_or_404(table, ref_id)
+    table.update_item(Key=_reference_key(ref_id), **_archive_update(item))
```

## Red

```
_ test_a_design_object_route_is_refused_by_name_in_a_workspace[/settings/design-system/references/{ref}] _
<scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py:378: in test_a_design_object_route_is_refused_by_name_in_a_workspace
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
E   AssertionError: assert (404, None) == (409, 'not_per_workspace_yet')
E     
E     At index 0 diff: 404 != 409
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_design_object_route_is_refused_by_name_in_a_workspace[/settings/design-system/references/{ref}]
============================== 1 failed in 0.98s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_company_context_workspace.py::test_a_design_object_route_is_refused_by_name_in_a_workspace[/settings/design-system/references/{ref}]
============================== 1 passed in 1.02s ===============================
```

```
============================== 1 passed in 1.01s ===============================
```

```
============================== 1 passed in 1.16s ===============================
```

## Reasons

- **tests_item**: archiving a reference inside workspace A, as A's admin who is also a deployment admin, is refused by name ('not per workspace yet') and changes no row of any scope.
- **real_path**: the settings Lambda's own routes run through its Powertools app (`world.call`, the cross-workspace suite's `settings_world`) over moto's DynamoDB tables (the aggregates table and the workspaces table with A's and B's members), with the handler's own scope, gates, stores (`shared/company_context.py`, `shared/onboarding.py`) and the projects seam's resolver. The seam's `RESOLVE` is set on by the test, as the flip will set it; the faked parts are the edges only: the deployment's design-tool secret and logo reads, which fail the test if reached.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected visions, guidelines, ids, statuses and rows are the test's literals (each value
  names its scope) or rows read back from the tables, not values the handler computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a37d6d19 at 0d60b9682 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
