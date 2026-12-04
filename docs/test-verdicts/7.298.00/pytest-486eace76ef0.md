---
item: 7.298.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_version_lives_under_its_own_keys
digest: cdbf0604fdda09b03325e8344366198069d401e29a518607d45d37550764a34a
verdict: ACCEPT
evaluator: voc-eval/225
author: voc-mp-g/author
sha: dd26f0997
tree: 65319a228d7b03d2917e76c9ae9bd02d8ce6e3ad
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype's outline and walkthrough take their workspace, and the prototype store keeps its own (3h-S7, part 2a): in a workspace a version's row, its object under `ws/{ws}/` and its pin form (under the workspace's own form id, stored on the row) are the workspace's; a save is the next version there; a saved version's pins and feedback are read from its own form; with the switch off a save is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_version_lives_under_its_own_keys
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A workspace's pin form row is written in the deployment's forms partition.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_pins.py b/voc-datalake/lambda/shared/prototype_pins.py
--- a/voc-datalake/lambda/shared/prototype_pins.py
+++ b/voc-datalake/lambda/shared/prototype_pins.py
@@ -190,7 +190,7 @@
     """
     form_id = scoped_pin_form_id(document_id, workspace=workspace)
     return {
-        'pk': pin_forms_pk(workspace=workspace), 'sk': f'FORM#{form_id}', 'form_id': form_id,
+        'pk': pin_forms_pk(workspace=None), 'sk': f'FORM#{form_id}', 'form_id': form_id,
         'form_type': FORM_TYPE_PROTOTYPE_PIN,
         'name': f'Pins: {title}'[:120],
         'enabled': True,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py F     [100%]
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:172: in test_a_workspace_stores_version_lives_under_its_own_keys
E   AssertionError: assert [('FEEDBACK_F...e15dc09d47b')] == [('WS#ws_01JC...e15dc09d47b')]
E     
E     At index 0 diff: ('FEEDBACK_FORM', 'FORM#pf_d22eae15dc09d47b') != ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'FORM#pf_d22eae15dc09d47b')
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_version_lives_under_its_own_keys
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `prototype_pins.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace stores version lives under its own keys.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's pin form row is written in the deployment's forms partition), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
