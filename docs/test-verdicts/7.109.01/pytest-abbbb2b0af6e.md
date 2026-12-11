---
item: 7.109.01
test: voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_a_workspaces_product_context_and_a_proposals_left_out_source_are_judged_by_their_routes
digest: ab99b82d2dbdb636d93f3980216d4a1faaff69867e3a20692aa749a15167b6c1
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-p7109-01/author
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

An erasure by email also reads the names of the sources an extract left out (a proposal's `skipped_sources`). A
proposal whose left-out source is named with the address is listed for review, as one whose sources read hold it
already was, and this holds in a workspace's projects as in the deployment's. The erasure also reads the product
description's text fields by the rule its one reader uses (`shared/product_proposals.py` `text_of`: a list field's
lines joined). Each match is listed by its route (`ws/<ws>/projects/<id>/product-context`, `…/product-proposals/<id>`)
and nothing is rewritten. The workspace's exports, which copy those rows, are closed.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_a_workspaces_product_context_and_a_proposals_left_out_source_are_judged_by_their_routes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's tree (1884a770), on Python 3.15.2. The author's tree was not edited.

## Break

`_proposal_texts` no longer reads `skipped_sources`, the 7.109.01 fix taken out (this verdict's original break).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/project_people.py b/voc-datalake/lambda/jobs/retention/project_people.py
--- a/voc-datalake/lambda/jobs/retention/project_people.py
+++ b/voc-datalake/lambda/jobs/retention/project_people.py
@@ -999,8 +999,7 @@
              if isinstance(entry.get(name), str)]
     for entry in entries:
         texts.extend(_texts_at(entry.get('citations'), 'quote'))
-    return [*texts, *_texts_at(row.get('questions'), 'question'), *_texts_at(row.get('sources'), 'name'),
-            *_texts_at(row.get('skipped_sources'), 'name')]
+    return [*texts, *_texts_at(row.get('questions'), 'question'), *_texts_at(row.get('sources'), 'name')]
 
 
 def _context_texts(row: Mapping[str, Any]) -> list[str]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAnErasureByEmailReachesTheWorkspacesProjects.test_a_workspaces_product_context_and_a_proposals_left_out_source_are_judged_by_their_routes _
voc-datalake/lambda/jobs/retention/test/test_project_erasure.py:429: in test_a_workspaces_product_context_and_a_proposals_left_out_source_are_judged_by_their_routes
    assert erasure_rows(aws, JOB_ID)[0]['files_needing_review']['keys'] == [
E   AssertionError: assert ['ws/ws_01JC3...duct-context'] == ['ws/ws_01JC3...ffffffffffff']
E     
E     Right contains one more item: 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/projects/proj_live_000001/product-proposals/pp_20261126T120005000000Z_ffffffffffff'
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_project_erasure.py::TestAnErasureByEmailReachesTheWorkspacesProjects::test_a_workspaces_product_context_and_a_proposals_left_out_source_are_judged_by_their_routes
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

voc-datalake/lambda/jobs/retention/test/test_project_erasure.py .        [100%]

============================== 1 passed in 0.55s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_project_erasure.py .        [100%]

============================== 1 passed in 0.56s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_project_erasure.py .        [100%]

============================== 1 passed in 0.56s ===============================
```

## Reasons

- **Tests the item.** Workspace A's live project holds three rows. Its product context names the address, upper
  case, in one line of a list field (`key_features`). One proposal names the address only as a left-out source's
  file name. A second proposal names a clean source. The test then runs an erasure by email and checks three
  things:
  - the job row's `files_needing_review` is exactly the context's route then the first proposal's route, under
    `ws/<ws>/`, and the clean proposal is not listed (a negative control);
  - the workspace's export object is deleted (`deleted_export_objects == 1`);
  - all three rows read back exactly as written, so nothing was rewritten.

  That is the Security bullet and the Internal bullet of the CHANGELOG, in a workspace.
- **Real path.** `handler.handle_event` runs the real retention worker: the job row, the workspace listing and walk,
  `ProjectPeopleEraser`'s proposals step with its projection, `_context`, `_proposal`, `_holds_it`, the exports
  close, and the job and audit rows. Only DynamoDB and S3 are faked, through the suite's moto fixture. The projection
  break shows that the Query's attribute list is on the path.
- **Not a tautology.** The expected keys are built from the test's literal workspace id, project id and proposal
  id. The unchanged-rows check compares with the dicts the test itself wrote. Nothing expected comes from the code
  under test.
- **Still true on the 7.109.00 base.** 7.109.00 changed `jobs/retention/copies.py` (`ItemDeleter._whole_upload`)
  and `shared/retention.py` (`whole_upload_key`, `_own_raw_key`, `item_raw_objects`). That code runs only when an
  erasure deletes a feedback item. It feeds the same `review_files` list (`runs.note_review_file`) as these routes.
  This test seeds no feedback item, so the list holds only the project walk's routes. The test compares the whole
  list, in order, so any key 7.109.00 added for this scenario would fail it, and it is green on the staged tree that
  sits on 7.109.00 (b9208710c). 7.109.00 did not touch this test file (its last change is 7.99.00's).
- **Fails on the break.** Line 412 fails with the proposal's route missing.
- **Stable.** Green 3/3 after the restore. The Lambda context is a mock with a fixed remaining time, and there is
  no sleep.
- **Runs in the gate.** `brief` resolved the node, its file holds no skip or xfail mark, and `check` (run after
  `accept`) reports no problem for this test.
- **Judged again** by voc-eval/28 on tree 494f2e2d (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/32 on the carried tree (1884a770, recorded at d8e375dab), with this verdict's original break. voc-eval/28's re-record used another break (`_context` reading the deployment's partition), which was red only by a KeyError before the test's assertion and should not have been accepted; it is replaced by this run's Break, Red and Green, red at the assertion.
- **Judged again** (voc-eval/67, tree 804db9ff: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/jobs/retention/project_people.py) red at line 412, green 3/3 (0.44, 0.44, 0.44 s).
- **Re-recorded** by voc-eval/231 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 3a35cad73): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.109.01: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 30 (at 5a86bab0d) as 7.109.01: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
