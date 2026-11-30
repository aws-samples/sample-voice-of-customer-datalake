---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_carries_their_category_scope_in_their_workspace[autofill]
digest: 8dae729639424cb3cbccd8c32829fbe6c3b4d887fbddaf6ef2993cd1ed5b157f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part
2), behind the projects seam. With `RESOLVE` on, a member's assist:
- starts its job in their workspace;
- reads that workspace's project, feedback (its date, category and channel partitions), labels and product context;
- carries their category scope;
- completes in the worker in that workspace.

With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_carries_their_category_scope_in_their_workspace[autofill]'
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The caller's category scope read from the deployment's configuration whatever the request's workspace, in the scratch
tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -234,3 +234,3 @@
     scope = category_gate.scope_for_event(app.current_event.raw_event, get_aggregates_table(),
-                                          workspace=_request_scope().workspace)
+                                          workspace=None)
     return category_access.scope_to_config(scope)
```

## Red

```
_ test_a_members_assist_carries_their_category_scope_in_their_workspace[autofill] _
<scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py:204: in test_a_members_assist_carries_their_category_scope_in_their_workspace
    assert row['config'][category_access.SCOPE_CONFIG_KEY]['source_deny'] == ['web']
E   AssertionError: assert ['email'] == ['web']
E     
E     At index 0 diff: 'email' != 'web'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_carries_their_category_scope_in_their_workspace[autofill]
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_a_members_assist_carries_their_category_scope_in_their_workspace[autofill]
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: A restricts `web` and the deployment restricts `email`. A's editor's job config carries A's
  restriction, and the worker applies it: A's only review, from `web`, never reaches a prompt.
- **real_path**: the real route, `_caller_category_scope`, the job's config and the worker's feedback read over moto's
  tables, with the configuration written through `put_config_item`.
- **fails_on_break**: with the deployment's configuration read, the job carries `['email']`, red at its own assertion.
- **not_tautology**: the expected deny list is a literal, distinct per scope.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a parametrized module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
