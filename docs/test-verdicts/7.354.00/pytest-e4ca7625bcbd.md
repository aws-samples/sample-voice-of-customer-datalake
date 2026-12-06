---
item: 7.354.00
test: voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
digest: 28d71e098f10df8c16e9dfbbaa74f5535b9f25992f683b4b4bd504f9689e45d0
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-S7's follow-ups from 7.297.00 to 7.299.00's landing (voc-lead, 18:05 UTC): an erasure reaches a workspace version's pins through the form its row names, and four of the slice's tests fail by their…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
```

## Break

The request's workspace dropped where the slice threads it: in `jobs/retention/pins.py`, `shaped, following = id_rows_page(view, project_pk(project_id, workspace=scope), at.get('prototypes_from'),` hands `workspace=None` (the deployment's) instead. In my scratch tree at train 7's frozen sha (f7af9095d, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/pins.py b/voc-datalake/lambda/jobs/retention/pins.py
index f155711ca..c9f82d398 100644
--- a/voc-datalake/lambda/jobs/retention/pins.py
+++ b/voc-datalake/lambda/jobs/retention/pins.py
@@ -122,7 +122,7 @@ class PinReplyEraser:
         each its key and the pin form id it stores): their pin forms to walk, each the one its row names
         (``form_id_of``: a workspace version's own scoped form since 3h-S7, else the deployment's ``pin_form_id`` of
         its document); a document id not shaped like one counted (``project_ids_malformed``)."""
-        shaped, following = id_rows_page(view, project_pk(project_id, workspace=scope), at.get('prototypes_from'),
+        shaped, following = id_rows_page(view, project_pk(project_id, workspace=None), at.get('prototypes_from'),
                                          PROTOTYPE_SK_PREFIX, is_project_id, self.run,
                                          KEY_ONLY if scope is None else _PROTOTYPE_PROJECTION)
         kept = [form_id_of({**row, 'document_id': document}) for document, row in shaped]
```

## Red

The test file run on this break (1 failed); this test's section, red at its own assertion:

```
_ TestTheDeploymentsErasureReachesEveryPinReply.test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names _
voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py:238: in test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
    assert reply['name'] == TEAM_MEMBER_NAME
E   AssertionError: assert 'rae@partner.example' == 'Team member'
E     
E     - Team member
E     + rae@partner.example

FAILED voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
============================== 1 failed in 1.16s ===============================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py .            [100%]

============================== 1 passed in 0.51s ===============================
```

## Reasons

What it asserts: Since 3h-S7 a version made in a workspace stores its own scoped pin form id (``PIN_FORM_FIELD``), never the deployment's ``pin_form_id`` of its document: the prototype walk reads it (``form_id_of``), so its pins are reached even when its form row is not in the forms partition (here never written). Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/retention/pins.py`, `shaped, following = id_rows_page(view, project_pk(project_id, workspace=scope), at.get('prototypes_from'),` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
