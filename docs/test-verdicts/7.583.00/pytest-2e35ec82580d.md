---
item: 7.583.00
test: voc-datalake/lambda/api/test/test_persona_writes_missing_persona.py::test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing
digest: 5cf982db7174264c6591b09950ba2518dd524b1f5525ca917145a7faf82e8749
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_writes_missing_persona.py::test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing fix staged), the gate's own pinned command. The author's tree was not edited. The break is the one this test was pre-judged on at voc-mp-h's 31fd3a32c (working number 7.600.00).

## Break

S1's fix put back for a persona's delete: a read that finds no persona no longer answers the 404 before any write (`_persona_name`'s check removed), so the delete goes on. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -4195,2 +4195,0 @@
-    if isinstance(response, dict) and not response.get('Item'):
-        raise NotFoundError('Persona not found')
```

## Red

```
_ test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing _
<scratch>/voc-datalake/lambda/api/test/test_persona_writes_missing_persona.py:54: in test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing
    with pytest.raises(NotFoundError, match=r'^Persona not found$'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError
FAILED <scratch>/voc-datalake/lambda/api/test/test_persona_writes_missing_persona.py::test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_persona_writes_missing_persona.py::test_a_delete_of_a_persona_the_project_does_not_hold_is_its_404_and_deletes_nothing
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.73s ===============================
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
