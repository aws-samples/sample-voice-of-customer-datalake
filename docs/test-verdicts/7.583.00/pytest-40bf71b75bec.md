---
item: 7.583.00
test: voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_resolves_the_workspace_before_its_409[POST /agents/engineering/runs]
digest: 5659eba50a6e8c011b52612d13d65e1ce009cc4ec8bcad7b21ba834af6c10992
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Item 1 of the owner's workspace-bounds proof: the cross-workspace route test with the projects seam on (PROJECTS_RESOLVE=true, which -c workspacesNative=true sets on every Lambda), as a deployment bo…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_resolves_the_workspace_before_its_409[POST /agents/engineering/runs]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing fix staged), the gate's own pinned command. The author's tree was not edited. The break is the one this test was pre-judged on at voc-mp-h's 31fd3a32c (working number 7.600.00).

## Break

S3's fix put back: the route not moved yet answers its 409 without resolving the workspace first (`refuse_if_not_moved`'s resolve dropped). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_workspace.py
+++ b/voc-datalake/lambda/shared/engineering_workspace.py
@@ -73,1 +73,0 @@
-        project_request_scope.project_scope(event.raw_event, fresh=False)
```

## Red

```
_ test_a_route_not_moved_yet_resolves_the_workspace_before_its_409[POST /agents/engineering/runs] _
<scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py:177: in test_a_route_not_moved_yet_resolves_the_workspace_before_its_409
    assert answers == [(404, {'success': False, 'error': NOT_FOUND})] * 3, answers
E   AssertionError: [(409, {'success': False, 'error': 'The engineering agents are not per workspace yet for this page: open it outside a ...ering agents are not per workspace yet for this page: open it outside a workspace.', 'code': 'not_per_workspace_yet'})]
E   assert [(409, {'succ...kspace_yet'})] == [(404, {'succ... not found'})]
E     
E     At index 0 diff: (409, {'success': False, 'error': 'The engineering agents are not per workspace yet for this page: open it outside a workspace.', 'code': 'not_per_workspace_yet'}) != (404, {'success': False, 'error': 'Workspace not found'})
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_resolves_the_workspace_before_its_409[POST /agents/engineering/runs]
============================== 1 failed in 1.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_engineering_settings_workspace.py::test_a_route_not_moved_yet_resolves_the_workspace_before_its_409[POST /agents/engineering/runs]
============================== 1 passed in 4.26s ===============================
```

```
============================== 1 passed in 4.81s ===============================
```

```
============================== 1 passed in 5.33s ===============================
```

## Reasons

- **tests_item**: a regression test of the fix: it pins the answer the fix gives (the 404 where the code before it
  answered the 500 or the 409).
- **real_path**: it drives the route's own handler (or the engineering family's own check) with only its store faked;
  what it asserts is that code's answer.
- **fails_on_break**: with the fix's own change put back it fails at its own assertion (Red below), as it did on the
  code before the fix (voc-mp-h's red first).
- **not_tautology**: the expected statuses are the test's literals; the break changes only the product lines above.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a pytest of the API or shared suite, named by itself.
