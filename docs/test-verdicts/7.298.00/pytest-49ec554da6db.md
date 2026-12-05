---
item: 7.298.00
test: voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
digest: a18c377f7c5b7d35b5011c79ec43c5ca25156a4e6446f3086c2722b74e1cf1df
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-g/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd26f0997, the carry's HEAD (it descends from each item's parent).

## Break

The feedback lists each version's pins from the deployment's pin partition.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_feedback.py b/voc-datalake/lambda/shared/prototype_feedback.py
--- a/voc-datalake/lambda/shared/prototype_feedback.py
+++ b/voc-datalake/lambda/shared/prototype_feedback.py
@@ -233,7 +233,7 @@
     pins: list[dict] = []
     cut: list[dict] = []
     for entry in read:
-        listed = prototype_pins.list_pins(pins_table, forms[entry['document_id']], status, workspace=workspace)
+        listed = prototype_pins.list_pins(pins_table, forms[entry['document_id']], status, workspace=None)
         if len(listed) >= prototype_pins.MAX_PINS_LISTED:
             cut.append({**entry, 'reason': CUT_REASON_PIN_CAP})
         pins += [{**pin, **entry} for pin in listed]
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py:303: in test_a_saved_versions_feedback_reads_each_versions_own_form
E   AssertionError: assert [] == ['own form']
E     
E     Right contains one more item: 'own form'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_prototype_routes_workspace.py::test_a_saved_versions_feedback_reads_each_versions_own_form
========================= 1 failed, 1 warning in 0.93s =========================
```

## Green

After `prototype_feedback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A saved versions feedback reads each versions own form.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (the feedback lists each version's pins from the deployment's pin partition), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 3ae5d0e2 at bd21202f1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
