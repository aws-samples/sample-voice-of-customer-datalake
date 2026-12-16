---
item: 7.354.00
test: voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
digest: 986fc0cf8c3c78342c6eeb45fb4338e0eba94c95dd93ea3f5bc57a743cf57b89
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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
@@ -122,7 +122,7 @@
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

```
_ TestTheDeploymentsErasureReachesEveryPinReply.test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py:241: in test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
    assert reply['name'] == TEAM_MEMBER_NAME
E   AssertionError: assert 'rae@partner.example' == 'Team member'
E     
E     - Team member
E     + rae@partner.example
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
============================== 1 failed in 0.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_pin_erasure.py::TestTheDeploymentsErasureReachesEveryPinReply::test_a_workspace_versions_pins_are_reached_through_the_form_its_row_names
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

What it asserts: Since 3h-S7 a version made in a workspace stores its own scoped pin form id (``PIN_FORM_FIELD``), never the deployment's ``pin_form_id`` of its document: the prototype walk reads it (``form_id_of``), so its pins are reached even when its form row is not in the forms partition (here never written). Run as registered, on the product code the break changes; its expected values are the test's own literals, not read back from that code. Red on this break, at its own assertion: the request's workspace dropped where the slice threads it: in `jobs/retention/pins.py`, `shaped, following = id_rows_page(view, project_pk(project_id, workspace=scope), at.get('prototypes_from'),` hands `workspace=None` (the deployment's) instead. (Lighter evaluation, plumbing behind RESOLVE: every isolation break of the slice was run against its registered tests at the frozen sha, voc-eval3's 18:44, 19:08 and 19:21 lines in voc-lead.md.)
- **Re-recorded** by voc-eval3/1: train 15's frozen sha (de1b9b9d9): the entry moved with 7.390.00's record-time changes; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
