---
item: 7.583.00
test: voc-datalake/lambda/shared/test/test_engineering_workspace.py::test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409
digest: 8407ab0d458884ec8892f8b045a2090da123f68b3139176dfff95cab5ffff791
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_engineering_workspace.py::test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing fix staged), the gate's own pinned command. The author's tree was not edited. The break is the one this test was pre-judged on at voc-mp-h's 31fd3a32c (working number 7.600.00).

## Break

S3's fix put back: a not-yet-switched engineering route refuses with the 409 before the workspace is resolved, so a workspace the caller may not enter gets the 409, not the one 404 (`refuse_if_not_moved`'s resolve dropped). In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/engineering_workspace.py
+++ b/voc-datalake/lambda/shared/engineering_workspace.py
@@ -73,1 +73,0 @@
-        project_request_scope.project_scope(event.raw_event, fresh=False)
```

## Red

```
_ test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409 _
<scratch>/voc-datalake/lambda/shared/test/test_engineering_workspace.py:118: in test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409
    assert isinstance(refused.value, NotFoundError), f'the 409, not the 404: {refused.value!r}'
E   AssertionError: the 409, not the 404: ConflictError('The engineering agents are not per workspace yet for this page: open it outside a workspace.')
E   assert False
E    +  where False = isinstance(ConflictError('The engineering agents are not per workspace yet for this page: open it outside a workspace.'), NotFoundError)
E    +    where ConflictError('The engineering agents are not per workspace yet for this page: open it outside a workspace.') = <ExceptionInfo ConflictError('The engineering agents are not per workspace yet for this page: open it outside a workspace.') tblen=4>.value
FAILED <scratch>/voc-datalake/lambda/shared/test/test_engineering_workspace.py::test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409
============================== 1 failed in 1.03s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_engineering_workspace.py::test_with_the_seam_on_a_workspace_the_caller_may_not_enter_is_its_404_not_the_409
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.70s ===============================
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
