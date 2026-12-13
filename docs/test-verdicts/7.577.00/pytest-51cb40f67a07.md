---
item: 7.577.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]
digest: c64ffb5fcea0a99a8329b37b0bd03e354a1318634b801abe12dd917ef1efa784
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 1 (7.577.00, voc-mp-e's working 7.598.00): M1 places the engineering agents' rows as
moving (E1's step copies voc-engineering's `WS#default#…` into default's id), so they no longer refuse as a blocker.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 56 (0cee5f603, tree 2dbe9b42f), the
gate's own pinned command.

## Break

7.577.00's own change put back: voc-engineering's `WS#default#` rows are the engineering family's blocker again, not
moving. (The call is split over two lines only so the gate's comments-only check, which takes a line starting with `*` for a comment, sees the changed code: Python's star-unpacking, not a comment. The behaviour is the one-line change's.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -330,1 +330,2 @@
-    *_forms('voc-engineering', MOVES, 'engineering', 'WS#default#', personal=True),
+    *_forms('voc-engineering',  # voc-eval2 break
+            BLOCKER, 'engineering', 'WS#default#', personal=True),  # voc-eval2 break
```

## Red

```
_ test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1832: in test_each_deployment_form_is_its_family
    assert (form.family, form.kind) == (family, kind)
E   AssertionError: assert ('engineering', 'blocker') == ('engineering', 'moves')
E     
E     At index 1 diff: 'blocker' != 'moves'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: the case pins 7.577.00's rule for this form: a voc-engineering row under `WS#default#` is the
  engineering family's, and it moves. It replaces 7.396.00's `…-engineering-blocker` case, whose outcome this release
  changed (its retire, `docs/test-verdicts/7.396.00/retire-412e8e9df4a7.md`).
- **real_path**: it drives M1's own placement of a deployment form (migration_families.py `FORMS`) through the script.
- **fails_on_break**: with 7.577.00's own change put back it fails at its own assertion on the form's kind (Red below).
- **not_tautology**: the expected family and kind are the case's literals; the break changes only the product line.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a parametrized pytest case of the migration suite, named by its id.
- **Judged again** by voc-eval2/1 on tree 94f71b76 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
