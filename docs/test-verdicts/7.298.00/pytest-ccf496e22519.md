---
item: 7.298.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_members_save_is_the_next_version_in_their_workspace_with_a_pin_form_of_its_own
digest: c98f67c7b0d60f26fdbefca653236c9f4e34c04e19e7d504898b10478742e274
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-g/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_members_save_is_the_next_version_in_their_workspace_with_a_pin_form_of_its_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

A workspace's pin form id is the deployment's (`scoped_pin_form_id` asked without its workspace).

```diff
diff --git a/voc-datalake/lambda/shared/prototype_pins.py b/voc-datalake/lambda/shared/prototype_pins.py
--- a/voc-datalake/lambda/shared/prototype_pins.py
+++ b/voc-datalake/lambda/shared/prototype_pins.py
@@ -188,7 +188,7 @@
     Feedback forms page lists it; ``enabled`` from the start because the widget
     is live in the HTML from the moment it is written.
     """
-    form_id = scoped_pin_form_id(document_id, workspace=workspace)
+    form_id = scoped_pin_form_id(document_id, workspace=None)
     return {
         'pk': pin_forms_pk(workspace=workspace), 'sk': f'FORM#{form_id}', 'form_id': form_id,
         'form_type': FORM_TYPE_PROTOTYPE_PIN,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:256: in test_a_members_save_is_the_next_version_in_their_workspace_with_a_pin_form_of_its_own
E   AssertionError: assert (Decimal('2')...a5c8248247c6') == (2, 'edit', '...d37ea284c365')
E     
E     At index 2 diff: 'pf_a43ea5c8248247c6' != 'pf_1b46d37ea284c365'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_members_save_is_the_next_version_in_their_workspace_with_a_pin_form_of_its_own
========================= 1 failed, 1 warning in 1.00s =========================
```

## Green

After `prototype_pins.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A members save is the next version in their workspace with a pin form of its own.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's pin form id is the deployment's (`scoped_pin_form_id` asked without its workspace)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
