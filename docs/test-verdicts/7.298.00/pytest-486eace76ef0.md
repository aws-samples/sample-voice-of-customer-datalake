---
item: 7.298.00
test: voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_version_lives_under_its_own_keys
digest: 66b8b8699e2b33a9e171fabfad7611c17c5a5d59821b182aa906874b54cb801c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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

The recorded break replayed on this tree; the test red at its own assertion:

```
___________ test_a_workspace_stores_version_lives_under_its_own_keys ___________
voc-datalake/lambda/shared/test/test_document_builder_workspace.py:189: in test_a_workspace_stores_version_lives_under_its_own_keys
    assert [(row['pk'], row['sk']) for row in pins.scan()['Items']] == [(f'WS#{A.ws}#FEEDBACK_FORM', f'FORM#{own}')]
E   AssertionError: assert [('FEEDBACK_F...e15dc09d47b')] == [('WS#ws_01JC...e15dc09d47b')]
E     
E     At index 0 diff: ('FEEDBACK_FORM', 'FORM#pf_d22eae15dc09d47b') != ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#FEEDBACK_FORM', 'FORM#pf_d22eae15dc09d47b')
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_document_builder_workspace.py::test_a_workspace_stores_version_lives_under_its_own_keys
============================== 1 failed in 0.61s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.59s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_document_builder_workspace.py .     [100%]

============================== 1 passed in 0.58s ===============================
```

## Reasons

- **Tests the item.** A workspace stores version lives under its own keys.
- **Real path.** The real projects handler (`lambda_handler` through the suite's world, the seam on) with the real pin, prototype and document stores over the suite's moto tables and bucket; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, rows, keys and texts are the test's literals and the suite's seed, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace's pin form row is written in the deployment's forms partition), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 7074298d, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Judged** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices as 7.298.00 (tree 65319a22, at dd26f0997), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 10's frozen 6aea60dc2 (voc-mp-g's 7.370.00 to 7.372.00 edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
